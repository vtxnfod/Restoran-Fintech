from rest_framework import serializers
from rest_framework.serializers import Serializer
from main.models import OrderItem, Order, Reservation


class OrderCreateSerializer(serializers.Serializer):
    branch_id = serializers.IntegerField()
    customer_name = serializers.CharField(max_length=120)
    customer_phone = serializers.CharField(max_length=30)
    order_type = serializers.ChoiceField(choices=['delivery', 'pickup', 'dine_in'])
    
class OrderItemSerializer(serializers.ModelSerializer):
    # item_name = serializers.CharField(source='menu_item.name', read_only=True)
    item_name = serializers.CharField(source='ovqat.name', read_only=True)
    class Meta:
        model = OrderItem
        fields = ['id', 'item_name', 'menu_item', 'quantity', 'unit_price']
        

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    class Meta: 
        model = Order
        fields = ['id', 'restaurant', 'branch', 'customer_name', 'customer_phone', 'order_type', 'status', 'courier', 'total_price', 'items', 'created_at']
        
        

class ReserveSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reservation
        fields = "__all__"