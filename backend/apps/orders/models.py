"""
Orders — Order and OrderItem models
"""
from django.db import models


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('confirmed',  'Confirmed'),
        ('preparing',  'Preparing'),
        ('ready',      'Ready'),
        ('delivered',  'Delivered'),
        ('cancelled',  'Cancelled'),
    ]

    customer_name    = models.CharField(max_length=200)
    customer_phone   = models.CharField(max_length=20)
    delivery_address = models.TextField(blank=True)
    gps_lat          = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    gps_lng          = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    delivery_note    = models.TextField(blank=True)
    total_price      = models.DecimalField(max_digits=10, decimal_places=2)
    status           = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    whatsapp_sent    = models.BooleanField(default=False)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders_order'
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        ordering = ['-created_at']

    def __str__(self):
        return f'Order #{self.id} — {self.customer_name} ({self.status})'


class OrderItem(models.Model):
    order        = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product_id   = models.IntegerField(null=True, blank=True)  # snapshot reference
    product_name = models.CharField(max_length=200)            # snapshot at order time
    unit_price   = models.DecimalField(max_digits=8, decimal_places=2)  # snapshot
    quantity     = models.PositiveIntegerField(default=1)
    notes        = models.TextField(blank=True)

    class Meta:
        db_table = 'orders_orderitem'
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'

    def __str__(self):
        return f'{self.quantity}× {self.product_name}'

    @property
    def subtotal(self):
        return self.unit_price * self.quantity
