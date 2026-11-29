from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="soc-dashboard"),
    path("visitors/<str:ip_address>/", views.visitor_detail, name="soc-visitor-detail"),
]
