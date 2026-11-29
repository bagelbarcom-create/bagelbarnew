"""
Orders — API Views
Guest users can place orders without authentication.
Order lookup requires order ID + phone number for security.
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Order
from .serializers import OrderCreateSerializer, OrderSerializer


@api_view(['POST'])
@permission_classes([AllowAny])
def create_order(request):
    """
    POST /api/v1/orders/
    Create a new order. No authentication required (guest checkout).
    """
    serializer = OrderCreateSerializer(data=request.data)
    if serializer.is_valid():
        order = serializer.save()
        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def order_status(request, order_id):
    """
    GET /api/v1/orders/{order_id}/?phone=+994501234567
    Look up order status. Requires phone number to prevent enumeration.
    """
    phone = request.query_params.get('phone', '').strip()
    if not phone:
        return Response(
            {'error': 'Phone number required to look up order.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        order = Order.objects.prefetch_related('items').get(
            id=order_id,
            customer_phone=phone
        )
    except Order.DoesNotExist:
        return Response(
            {'error': 'Order not found.'},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(OrderSerializer(order).data)
