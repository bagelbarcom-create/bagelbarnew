from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='soc-dashboard'),
    path('visitors/<int:pk>/', views.visitor_detail, name='soc-visitor-detail'),
]
