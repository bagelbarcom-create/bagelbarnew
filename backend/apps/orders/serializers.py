"""
Orders — Serializers
"""
from rest_framework import serializers
from .models import Order, OrderItem
from apps.catalog.models import Product


class OrderItemInputSerializer(serializers.Serializer):
    """Used when creating an order — references product by ID."""
    product_id = serializers.IntegerField()
    quantity   = serializers.IntegerField(min_value=1, max_value=99)
    notes      = serializers.CharField(max_length=500, allow_blank=True, required=False)


class OrderCreateSerializer(serializers.Serializer):
    """Input for POST /api/v1/orders/"""
    customer_name    = serializers.CharField(max_length=200)
    customer_phone   = serializers.CharField(max_length=20)
    delivery_address = serializers.CharField(max_length=1000, allow_blank=True, required=False)
    gps_lat          = serializers.DecimalField(max_digits=10, decimal_places=7, required=False, allow_null=True)
    gps_lng          = serializers.DecimalField(max_digits=10, decimal_places=7, required=False, allow_null=True)
    delivery_note    = serializers.CharField(max_length=500, allow_blank=True, required=False)
    items            = OrderItemInputSerializer(many=True, min_length=1)

    def validate_items(self, items):
        product_ids = [i['product_id'] for i in items]
        products = Product.objects.filter(id__in=product_ids, is_available=True)
        found_ids = set(products.values_list('id', flat=True))
        missing = set(product_ids) - found_ids
        if missing:
            raise serializers.ValidationError(f'Products not found or unavailable: {missing}')
        # Attach product objects for use in create()
        self._products = {p.id: p for p in products}
        return items

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        products = getattr(self, '_products', {})

        # Calculate total
        total = sum(
            products[item['product_id']].price * item['quantity']
            for item in items_data
        )

        order = Order.objects.create(total_price=total, **validated_data)

        for item in items_data:
            product = products[item['product_id']]
            OrderItem.objects.create(
                order=order,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=item['quantity'],
                notes=item.get('notes', ''),
            )

        return order


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product_id', 'product_name', 'unit_price', 'quantity', 'notes', 'subtotal']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'customer_name', 'customer_phone',
            'delivery_address', 'gps_lat', 'gps_lng', 'delivery_note',
            'total_price', 'status', 'whatsapp_sent',
            'created_at', 'updated_at', 'items'
        ]
