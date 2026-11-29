"""
Catalog — Category and Product models
"""
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    order_index = models.PositiveIntegerField(default=0, help_text='Display order')

    class Meta:
        db_table = 'catalog_category'
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['order_index', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='products'
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    emoji = models.CharField(max_length=10, blank=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'catalog_product'
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        ordering = ['category__order_index', 'name']
        indexes = [
            models.Index(fields=['category', 'is_available']),
        ]

    def __str__(self):
        return f'{self.emoji} {self.name} — {self.price} ₼'
