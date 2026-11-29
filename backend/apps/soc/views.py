from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def soc_required(view_func):
    @wraps(view_func)
    @login_required(login_url="/admin/login/")
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not (user.is_superuser or getattr(user, "is_soc_admin", False)):
            return render(request, "soc/403.html", status=403)
        return view_func(request, *args, **kwargs)
    return wrapper


@soc_required
def dashboard(request):
    from apps.monitoring.views import dashboard as monitoring_dashboard
    return monitoring_dashboard(request)


@soc_required
def visitor_detail(request, ip_address):
    from apps.monitoring.views import visitor_detail as monitoring_visitor_detail
    return monitoring_visitor_detail(request, ip_address)
