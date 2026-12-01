import ipaddress
import logging
import re
import time
from pathlib import Path

from django.conf import settings
from django.db.models import F
from django.utils import timezone

from .models import RequestEvent, Visitor

logger = logging.getLogger(__name__)
SKIP_PATHS = ("/static/", "/media/", "/favicon.ico", "/healthz", "/admin/", "/soc/")


def _reader_for(configured_path, default_filename):
    if not configured_path:
        return None
    try:
        import geoip2.database
        path = Path(configured_path)
        if path.suffix.lower() != ".mmdb":
            path /= default_filename
        return geoip2.database.Reader(str(path)) if path.is_file() else None
    except Exception:
        return None


_city_reader = _reader_for(
    getattr(settings, "GEOIP2_DB_PATH", "") or getattr(settings, "GEOIP_PATH", ""),
    "GeoLite2-City.mmdb",
)
_asn_reader = _reader_for(
    getattr(settings, "GEOIP_ASN_DB_PATH", ""), "GeoLite2-ASN.mmdb"
)


def _first_ip(value):
    """Return the first valid IP from a possibly comma-separated header."""
    for part in str(value or "").split(","):
        candidate = part.strip()
        if not candidate:
            continue
        try:
            return ipaddress.ip_address(candidate)
        except ValueError:
            continue
    return None


def get_real_ip(request):
    """Resolve the visitor IP without trusting arbitrary client headers.

    Vercel overwrites X-Forwarded-For and sets X-Vercel-ID on every request it
    handles, so its IP headers are only used when explicitly enabled and the
    Vercel marker is present. CF-Connecting-IP is client-controlled unless the
    origin only accepts Cloudflare traffic, so it needs its own opt-in plus a
    CF-Ray header. REMOTE_ADDR is always the final fallback.
    """
    meta = request.META

    if getattr(settings, "TRUST_CLOUDFLARE", False) and meta.get("HTTP_CF_RAY"):
        ip = _first_ip(meta.get("HTTP_CF_CONNECTING_IP", ""))
        if ip:
            return ip

    if getattr(settings, "TRUST_VERCEL_PROXY", False) and meta.get("HTTP_X_VERCEL_ID"):
        for header in (
            "HTTP_X_VERCEL_FORWARDED_FOR",
            "HTTP_X_FORWARDED_FOR",
            "HTTP_X_REAL_IP",
        ):
            ip = _first_ip(meta.get(header, ""))
            if ip:
                return ip

    ip = _first_ip(meta.get("REMOTE_ADDR", ""))
    return ip or ipaddress.ip_address("127.0.0.1")


def parse_user_agent(user_agent):
    browser_name, browser_version = "Other", ""
    for name, pattern in (
        ("Edge", r"Edg(?:A|iOS)?/([\d.]+)"),
        ("Opera", r"OPR/([\d.]+)"),
        ("Firefox", r"(?:Firefox|FxiOS)/([\d.]+)"),
        ("Chrome", r"(?:Chrome|CriOS)/([\d.]+)"),
        ("Safari", r"Version/([\d.]+).*Safari"),
    ):
        match = re.search(pattern, user_agent, re.IGNORECASE)
        if match:
            browser_name, browser_version = name, match.group(1)
            break
    ua = user_agent.lower()
    if "windows" in ua:
        os_name = "Windows"
    elif any(value in ua for value in ("iphone", "ipad", "ipod")):
        os_name = "iOS"
    elif "android" in ua:
        os_name = "Android"
    elif "cros " in ua:
        os_name = "Chrome OS"
    elif "mac os x" in ua or "macintosh" in ua:
        os_name = "macOS"
    elif "linux" in ua:
        os_name = "Linux"
    else:
        os_name = "Other"
    return browser_name, browser_version, os_name


def enrich_visitor(visitor):
    ip = ipaddress.ip_address(str(visitor.ip_address))
    if not ip.is_global:
        visitor.country_code = "LOCAL"
        visitor.country_name = "Local Network"
        visitor.is_enriched = True
        visitor.save(update_fields=["country_code", "country_name", "is_enriched"])
        return
    fields = []
    if _city_reader:
        try:
            result = _city_reader.city(str(ip))
            visitor.country_code = result.country.iso_code or ""
            visitor.country_name = result.country.name or ""
            visitor.region = result.subdivisions.most_specific.name or ""
            visitor.city = result.city.name or ""
            fields += ["country_code", "country_name", "region", "city"]
        except Exception:
            pass
    if _asn_reader:
        try:
            result = _asn_reader.asn(str(ip))
            visitor.asn = (
                f"AS{result.autonomous_system_number}"
                if result.autonomous_system_number else ""
            )
            visitor.isp = result.autonomous_system_organization or ""
            fields += ["asn", "isp"]
        except Exception:
            pass
    if _city_reader or _asn_reader:
        visitor.is_enriched = True
        fields.append("is_enriched")
        visitor.save(update_fields=fields)


class VisitorMonitoringMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if any(request.path.startswith(path) for path in SKIP_PATHS):
            return self.get_response(request)
        started = time.monotonic()
        response = self.get_response(request)
        elapsed_ms = int((time.monotonic() - started) * 1000)
        try:
            visitor, created = Visitor.objects.get_or_create(
                ip_address=str(get_real_ip(request)),
                defaults={"request_count": 1},
            )
            if not created:
                Visitor.objects.filter(pk=visitor.pk).update(
                    last_seen=timezone.now(), request_count=F("request_count") + 1
                )
                visitor.refresh_from_db()
            if not visitor.is_enriched and (_city_reader or _asn_reader):
                enrich_visitor(visitor)
            if visitor.abuse_score == -1 and getattr(settings, "ABUSEIPDB_API_KEY", ""):
                from .threat import enrich_threat
                enrich_threat(visitor)
            user_agent = request.META.get("HTTP_USER_AGENT", "")[:512]
            browser, version, os_name = parse_user_agent(user_agent)
            RequestEvent.objects.create(
                visitor=visitor,
                method=request.method[:10],
                path=request.path[:500],
                status_code=response.status_code,
                response_ms=elapsed_ms,
                cf_ray_id=request.META.get("HTTP_CF_RAY", "")[:50],
                user_agent=user_agent,
                browser_name=browser,
                browser_version=version,
                os_name=os_name,
            )
        except Exception:
            logger.exception("Visitor monitoring could not save a request.")
        return response
