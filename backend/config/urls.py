"""
THE BAGEL BAR - Root URL Configuration
"""
from django.contrib import admin
from django.db import connection
from django.http import FileResponse, HttpResponse, JsonResponse
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from django.views.generic import TemplateView


def healthz(request):
    try:
        connection.ensure_connection()
    except Exception:
        return HttpResponse("unhealthy", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")


def api_status(request):
    return JsonResponse({
        "service": "The Bagel BAR API",
        "status": "ok",
        "admin": "/admin/",
    })


def storefront(request):
    """Serve the unchanged static storefront at the public root."""
    html_path = settings.STOREFRONT_HTML
    if not html_path.is_file():
        return HttpResponse("Storefront is not available.", status=503)
    return FileResponse(html_path.open("rb"), content_type="text/html; charset=utf-8")


urlpatterns = [
    path("", storefront, name="storefront"),
    path("privacy/", TemplateView.as_view(template_name="privacy.html"), name="privacy"),
    path("api/status/", api_status, name="api-status"),
    path("healthz", healthz, name="healthz"),
    path("healthz/", healthz),
    path("admin/", admin.site.urls),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/catalog/", include("apps.catalog.urls")),
    path("api/v1/orders/", include("apps.orders.urls")),
    path("api/v1/delivery/", include("apps.delivery.urls")),
    path("api/v1/monitoring/", include("apps.monitoring.urls")),
    path("soc/", include("apps.soc.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
