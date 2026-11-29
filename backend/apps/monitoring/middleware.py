import time
from django.utils import timezone
from .models import Visitor, RequestEvent

SKIP_PATHS = ("/static/", "/media/", "/favicon.ico", "/healthz")

try:
    import geoip2.database
    from django.conf import settings
    _geoip_reader = geoip2.database.Reader(str(settings.GEOIP_PATH / "GeoLite2-City.mmdb"))
    GEOIP_AVAILABLE = True
except Exception:
    _geoip_reader = None
    GEOIP_AVAILABLE = False


def get_real_ip(request):
    cf_ip = request.META.get("HTTP_CF_CONNECTING_IP", "").strip()
    if cf_ip:
        return cf_ip
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


def enrich_visitor(visitor):
    if visitor.is_enriched or not GEOIP_AVAILABLE:
        return
    ip = str(visitor.ip_address)
    if ip in ("127.0.0.1", "::1") or ip.startswith("192.168.") or ip.startswith("10."):
        visitor.country_code = "LOCAL"
        visitor.country_name = "Local Network"
        visitor.is_enriched = True
        visitor.save(update_fields=["country_code", "country_name", "is_enriched"])
        return
    try:
        response = _geoip_reader.city(ip)
        visitor.country_code = response.country.iso_code or ""
        visitor.country_name = response.country.name or ""
        visitor.region = response.subdivisions.most_specific.name or ""
        visitor.city = response.city.name or ""
        visitor.is_enriched = True
        visitor.save(update_fields=[
            "country_code", "country_name", "region", "city", "is_enriched"
        ])
    except Exception:
        visitor.is_enriched = True
        visitor.save(update_fields=["is_enriched"])


class VisitorMonitoringMiddleware:
    """Visitor tracking + GeoIP enrichment middleware"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if any(path.startswith(p) for p in SKIP_PATHS):
            return self.get_response(request)

        t0 = time.monotonic()
        response = self.get_response(request)
        elapsed_ms = int((time.monotonic() - t0) * 1000)

        try:
            ip = get_real_ip(request)
            from ipaddress import ip_address
            ip_obj = ip_address(ip)

            visitor, _ = Visitor.objects.get_or_create(ip_address=ip_obj)
            Visitor.objects.filter(pk=visitor.pk).update(
                last_seen=timezone.now(),
                request_count=visitor.request_count + 1,
            )
            visitor.refresh_from_db()

            if not visitor.is_enriched:
                enrich_visitor(visitor)

            # Threat check (async-style: only if not checked)
            if visitor.abuse_score == -1:
                from .threat import enrich_threat
                enrich_threat(visitor)

            ua = request.META.get("HTTP_USER_AGENT", "")[:512]
            cf_ray = request.META.get("HTTP_CF_RAY", "")[:64]

            RequestEvent.objects.create(
                visitor=visitor,
                method=request.method,
                path=path[:500],
                status_code=response.status_code,
                response_ms=elapsed_ms,
                cf_ray_id=cf_ray,
                user_agent=ua,
            )
        except Exception:
            pass

        return response
