from django.urls import path
from . import views

urlpatterns = [
    path('', views.create_order, name='orders-create'),
    path('<int:order_id>/', views.order_status, name='orders-status'),
]
