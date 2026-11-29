from datetime import timedelta
import ipaddress

from django.core.paginator import Paginator
from django.db.models import Count, Max
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET
from rest_framework import generics

from apps.soc.permissions import IsSOCAdmin
from .models import RequestEvent, Visitor
from .serializers import RequestEventSerializer, VisitorSerializer


SITE_ACTIVITY_ACTIONS = {
    "page-view",
    "menu-category-cafe",
    "menu-category-dessert",
    "cart-change",
    "checkout-step-1",
    "checkout-step-2",
    "checkout-step-3",
    "checkout-step-4",
    "checkout-step-5",
    "whatsapp-order",
}


@require_GET
def activity_beacon(request, action):
    """A limited beacon for approved storefront activity labels."""
    if action not in SITE_ACTIVITY_ACTIONS:
        return HttpResponse(status=404)
    response = HttpResponse(status=204)
    response["Cache-Control"] = "no-store, max-age=0"
    response["Pragma"] = "no-cache"
    return response


class VisitorListView(generics.ListAPIView):
    queryset = Visitor.objects.all().order_by("-last_seen")
    serializer_class = VisitorSerializer
    permission_classes = [IsSOCAdmin]


class VisitorDetailView(generics.RetrieveAPIView):
    queryset = Visitor.objects.all()
    serializer_class = VisitorSerializer
    permission_classes = [IsSOCAdmin]


class RequestEventListView(generics.ListAPIView):
    serializer_class = RequestEventSerializer
    permission_classes = [IsSOCAdmin]

    def get_queryset(self):
        return RequestEvent.objects.all().order_by("-timestamp")[:200]


def dashboard(request):
    now = timezone.localtime()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    visitors = Paginator(
        Visitor.objects.order_by("-last_seen", "ip_address"), 100
    ).get_page(request.GET.get("page"))
    return render(request, "soc/dashboard.html", {
        "visitors": visitors,
        "threats": Visitor.objects.filter(is_threat=True).count(),
        "total": Visitor.objects.count(),
        "events_today": RequestEvent.objects.filter(
            timestamp__gte=start_of_day,
            timestamp__lt=start_of_day + timedelta(days=1),
        ).count(),
    })


def visitor_detail(request, ip_address):
    try:
        normalized_ip = ipaddress.ip_address(ip_address)
    except ValueError as exc:
        raise Http404("Visitor not found.") from exc
    visitor = get_object_or_404(Visitor, ip_address=normalized_ip)
    request_history = RequestEvent.objects.filter(visitor=visitor)
    events = Paginator(
        request_history.order_by("-timestamp"), 100
    ).get_page(request.GET.get("page"))
    endpoint_stats = (
        request_history.values("path")
        .annotate(requests=Count("pk"), last_seen=Max("timestamp"))
        .order_by("-requests", "path")[:20]
    )
    return render(request, "soc/visitor_detail.html", {
        "visitor": visitor,
        "events": events,
        "event_count": visitor.request_count,
        "endpoint_stats": endpoint_stats,
    })
