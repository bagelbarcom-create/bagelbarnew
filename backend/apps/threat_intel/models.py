"""
Threat Intelligence — IP Reputation storage
"""
from django.db import models


class IPReputation(models.Model):
    ip_address   = models.GenericIPAddressField(unique=True, db_index=True)
    provider     = models.CharField(max_length=100, default='abuseipdb')
    score        = models.IntegerField(null=True, blank=True, help_text='Abuse confidence score 0-100')
    is_malicious = models.BooleanField(null=True, blank=True)
    raw_result   = models.JSONField(default=dict, blank=True)
    looked_up_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'threat_intel_ipreputation'
        verbose_name = 'IP Reputation'
        verbose_name_plural = 'IP Reputations'

    def __str__(self):
        return f'{self.ip_address} — score:{self.score}'
