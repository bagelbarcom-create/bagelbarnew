"""
AbuseIPDB threat intelligence integration.
Checks an IP address against AbuseIPDB and updates Visitor record.
"""
import requests
from django.conf import settings


ABUSEIPDB_URL = "https://api.abuseipdb.com/api/v2/check"
THREAT_THRESHOLD = 25  # 25+ score = suspicious


def check_ip(ip: str) -> dict:
    """
    Query AbuseIPDB for an IP address.
    Returns dict with abuseConfidenceScore, countryCode, isp, etc.
    Returns None on error.
    """
    api_key = getattr(settings, "ABUSEIPDB_API_KEY", "")
    if not api_key:
        return None

    try:
        response = requests.get(
            ABUSEIPDB_URL,
            headers={
                "Accept": "application/json",
                "Key": api_key,
            },
            params={
                "ipAddress": ip,
                "maxAgeInDays": 90,
            },
            timeout=5,
        )
        if response.status_code == 200:
            return response.json().get("data", {})
    except Exception:
        pass
    return None


def enrich_threat(visitor):
    """
    Check visitor IP against AbuseIPDB and update record.
    Only runs if abuse_score == -1 (not yet checked).
    """
    if visitor.abuse_score != -1:
        return

    ip = str(visitor.ip_address)
    # Skip local IPs
    if ip in ("127.0.0.1", "::1") or ip.startswith("192.168.") or ip.startswith("10."):
        visitor.abuse_score = 0
        visitor.is_threat = False
        visitor.save(update_fields=["abuse_score", "is_threat"])
        return

    data = check_ip(ip)
    if data:
        score = data.get("abuseConfidenceScore", 0)
        visitor.abuse_score = score
        visitor.is_threat = score >= THREAT_THRESHOLD
        # Also fill ISP if empty
        if not visitor.isp and data.get("isp"):
            visitor.isp = data["isp"][:100]
        visitor.save(update_fields=["abuse_score", "is_threat", "isp"])
    else:
        # API unavailable - mark as checked with 0
        visitor.abuse_score = 0
        visitor.save(update_fields=["abuse_score"])
