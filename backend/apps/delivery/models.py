"""
Delivery — Delivery status tracking per order
"""
from django.db import models
from apps.orders.models import Order


class DeliveryInfo(models.Model):
    STATUS_CHOICES = [
        ('pending',     'Pending'),
        ('assigned',    'Assigned to courier'),
        ('picked_up',   'Picked up'),
        ('en_route',    'En route'),
        ('delivered',   'Delivered'),
        ('failed',      'Failed'),
    ]

    order           = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='delivery')
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    courier_name    = models.CharField(max_length=200, blank=True)
    courier_phone   = models.CharField(max_length=20, blank=True)
    estimated_minutes = models.PositiveIntegerField(null=True, blank=True)
    delivered_at    = models.DateTimeField(null=True, blank=True)
    notes           = models.TextField(blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'delivery_info'
        verbose_name = 'Delivery'
        verbose_name_plural = 'Deliveries'

    def __str__(self):
        return f'Delivery for Order #{self.order_id} — {self.status}'
