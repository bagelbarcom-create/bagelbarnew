from django.urls import path
from . import views

urlpatterns = [
    path('categories/', views.CategoryListView.as_view(), name='catalog-categories'),
    path('products/', views.ProductListView.as_view(), name='catalog-products'),
    path('products/<int:pk>/', views.ProductDetailView.as_view(), name='catalog-product-detail'),
]
