from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from apps.monitoring.models import Visitor, RequestEvent


def soc_required(view_func):
    """SOC admin check decorator"""
    @login_required(login_url='/admin/login/')
    def wrapper(request, *args, **kwargs):
        if not getattr(request.user, 'is_soc_admin', False):
            return render(request, 'soc/403.html', status=403)
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


@soc_required
def dashboard(request):
    visitors = Visitor.objects.all().order_by('-last_seen')[:50]
    threats = Visitor.objects.filter(is_threat=True).count()
    total = Visitor.objects.count()
    events_today = RequestEvent.objects.count()
    return render(request, 'soc/dashboard.html', {
        'visitors': visitors,
        'threats': threats,
        'total': total,
        'events_today': events_today,
    })


@soc_required
def visitor_detail(request, pk):
    visitor = get_object_or_404(Visitor, pk=pk)
    events = RequestEvent.objects.filter(visitor=visitor).order_by('-timestamp')[:100]
    return render(request, 'soc/visitor_detail.html', {
        'visitor': visitor,
        'events': events,
    })
