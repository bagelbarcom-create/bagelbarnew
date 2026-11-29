from rest_framework import serializers
from .models import Visitor, RequestEvent


class VisitorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Visitor
        fields = [
            'id', 'ip_address', 'first_seen', 'last_seen',
            'request_count', 'country_code', 'country_name',
            'region', 'city', 'asn', 'isp', 'is_enriched',
            'abuse_score', 'is_threat',
        ]


class RequestEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestEvent
        fields = [
            'id', 'visitor', 'timestamp', 'method', 'path',
            'status_code', 'response_ms', 'cf_ray_id',
            'user_agent', 'browser_name', 'browser_version', 'os_name',
        ]
