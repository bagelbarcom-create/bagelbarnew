"""
Threat Intelligence — AbuseIPDB reputation lookup

API key stored in .env as ABUSEIPDB_API_KEY (never in source code).
Free tier: 1000 checks/day.

Important: reputation score is NOT proof of malicious activity.
"""
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

ABUSEIPDB_URL = 'https://api.abuseipdb.com/api/v2/check'


def check_ip_reputation(ip_address: str) -> dict:
    """
    Look up IP reputation from AbuseIPDB.
    Returns result dict or empty dict on failure.
    """
    api_key = getattr(settings, 'ABUSEIPDB_API_KEY', '')
    if not api_key:
        return {}

    try:
        response = requests.get(
            ABUSEIPDB_URL,
            headers={'Key': api_key, 'Accept': 'application/json'},
            params={'ipAddress': ip_address, 'maxAgeInDays': 90},
            timeout=5,
        )
        response.raise_for_status()
        data = response.json().get('data', {})

        score = data.get('abuseConfidenceScore', 0)
        result = {
            'score': score,
            'is_malicious': score > 50,  # Threshold — not definitive
            'raw_result': data,
        }

        # Store in DB
        from apps.threat_intel.models import IPReputation
        IPReputation.objects.update_or_create(
            ip_address=ip_address,
            defaults={
                'provider': 'abuseipdb',
                'score': score,
                'is_malicious': result['is_malicious'],
                'raw_result': data,
            }
        )
        return result

    except Exception as e:
        logger.warning(f'AbuseIPDB lookup failed for {ip_address}: {e}')
        return {}
