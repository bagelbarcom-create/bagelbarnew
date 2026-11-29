from django.contrib import admin
from .models import Visitor, RequestEvent


class RequestEventInline(admin.TabularInline):
    model = RequestEvent
    extra = 0
    readonly_fields = ('timestamp', 'method', 'path', 'status_code', 'response_ms', 'user_agent')
    max_num = 20
    can_delete = False


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'country_name', 'city', 'request_count', 'abuse_score', 'is_threat', 'last_seen')
    list_filter = ('is_threat', 'is_enriched', 'country_code')
    search_fields = ('ip_address', 'country_name', 'city', 'isp')
    readonly_fields = ('ip_address', 'first_seen', 'last_seen', 'request_count',
                       'country_code', 'country_name', 'region', 'city', 'asn', 'isp',
                       'is_enriched', 'abuse_score', 'is_threat')
    inlines = [RequestEventInline]
    ordering = ('-last_seen',)


@admin.register(RequestEvent)
class RequestEventAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'visitor', 'method', 'path', 'status_code', 'response_ms')
    list_filter = ('method', 'status_code')
    search_fields = ('path', 'user_agent')
    readonly_fields = ('timestamp', 'visitor', 'method', 'path', 'status_code', 'response_ms', 'cf_ray_id', 'user_agent', 'browser_name', 'browser_version', 'os_name')
    ordering = ('-timestamp',)
