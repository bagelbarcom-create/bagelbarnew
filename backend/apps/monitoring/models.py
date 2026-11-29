"""
Monitoring — Visitor and request tracking

Privacy rules (from master prompt):
- Do NOT store: passwords, auth tokens, cookies, auth headers,
  payment info, raw POST bodies, sensitive query params
- Use CF-Connecting-IP, NOT X-Forwarded-For
- Do NOT claim IP = person
"""
from django.db import models


class Visitor(models.Model):
    """
    Represents a unique IP address that has visited the site.
    One Visitor can have many RequestEvents.
    """
    ip_address    = models.GenericIPAddressField(db_index=True)
    first_seen    = models.DateTimeField(auto_now_add=True)
    last_seen     = models.DateTimeField(auto_now=True)
    request_count = models.PositiveIntegerField(default=1)

    # Network enrichment (filled by GeoIP)
    country_code  = models.CharField(max_length=10, blank=True)
    country_name  = models.CharField(max_length=100, blank=True)
    region        = models.CharField(max_length=100, blank=True)
    city          = models.CharField(max_length=100, blank=True)
    asn           = models.CharField(max_length=20, blank=True)
    isp           = models.CharField(max_length=200, blank=True)
    is_enriched   = models.BooleanField(default=False)

    # Threat intelligence (filled by AbuseIPDB)
    abuse_score   = models.IntegerField(default=-1)
    is_threat     = models.BooleanField(default=False)

    class Meta:
        db_table = 'monitoring_visitor'
        verbose_name = 'Visitor'
        verbose_name_plural = 'Visitors'
        indexes = [
            models.Index(fields=['ip_address']),
            models.Index(fields=['country_code']),
            models.Index(fields=['last_seen']),
        ]

    def __str__(self):
        return f'{self.ip_address} ({self.country_code or "??"}) — {self.request_count} requests'


class RequestEvent(models.Model):
    """
    One HTTP request captured by the monitoring middleware.
    Does NOT store: cookies, auth headers, POST bodies, sensitive params.
    """
    visitor         = models.ForeignKey(
        Visitor, on_delete=models.CASCADE, related_name='requests'
    )
    timestamp       = models.DateTimeField(auto_now_add=True, db_index=True)
    method          = models.CharField(max_length=10)
    path            = models.CharField(max_length=500, db_index=True)
    status_code     = models.SmallIntegerField(null=True, blank=True)
    response_ms     = models.IntegerField(null=True, blank=True)
    cf_ray_id       = models.CharField(max_length=50, blank=True)
    user_agent      = models.TextField(blank=True)
    browser_name    = models.CharField(max_length=100, blank=True)
    browser_version = models.CharField(max_length=50, blank=True)
    os_name         = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'monitoring_requestevent'
        verbose_name = 'Request Event'
        verbose_name_plural = 'Request Events'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['visitor', 'timestamp']),
            models.Index(fields=['path', 'timestamp']),
            models.Index(fields=['status_code']),
        ]

    def __str__(self):
        return f'{self.method} {self.path} → {self.status_code}'
