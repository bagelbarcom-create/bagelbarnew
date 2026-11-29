"""
Network Intelligence — GeoIP2 + ASN enrichment

Uses MaxMind GeoLite2-City database (free, requires registration).
Download from: https://dev.maxmind.com/geoip/geolite2-free-geolocation-data

Set GEOIP2_DB_PATH in .env to the path of GeoLite2-City.mmdb
"""
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def enrich_ip(ip_address: str) -> dict:
    """
    Look up GeoIP data for an IP address.
    Returns dict with country, region, city, asn, isp.
    Returns empty dict if GeoIP DB not configured or lookup fails.
    """
    db_path = getattr(settings, 'GEOIP2_DB_PATH', '')
    if not db_path:
        return {}

    try:
        import geoip2.database
        import geoip2.errors

        with geoip2.database.Reader(db_path) as reader:
            response = reader.city(ip_address)
            return {
                'country_code': response.country.iso_code or '',
                'country_name': response.country.name or '',
                'region': response.subdivisions.most_specific.name or '',
                'city': response.city.name or '',
                'asn': '',   # City DB doesn't have ASN — use separate ASN DB
                'isp': '',
            }
    except Exception as e:
        logger.debug(f'GeoIP lookup failed for {ip_address}: {e}')
        return {}


def enrich_visitor(visitor_id: int):
    """
    Enrich a Visitor record with GeoIP data.
    Called after visitor creation.
    """
    from apps.monitoring.models import Visitor

    try:
        visitor = Visitor.objects.get(pk=visitor_id)
        if visitor.is_enriched:
            return

        data = enrich_ip(visitor.ip_address)
        if data:
            Visitor.objects.filter(pk=visitor_id).update(
                is_enriched=True,
                **data
            )
    except Exception as e:
        logger.warning(f'Visitor enrichment failed: {e}')
