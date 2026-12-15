from django.db import transaction
from .models import Order, OrderItem, Savat

@transaction.atomic
def create_order_from_cart(session_key, branch, customer_name, customer_phone, order_type):
        cart_items = Savat.objects.filter(session_key=session_key)
        if not cart_items.exists():
            raise ValueError('Корзина пуста')

        order = Order.objects.create(
        restaurant=branch.restaurant,
        branch=branch,
        customer_name=customer_name,
        customer_phone=customer_phone,
        order_type=order_type,
    )
        
        total_price = 0
        for p in cart_items:
            unit_price = p.ovqat.get_raw_price()
            total_price += unit_price * p.quantity
            
            OrderItem.objects.create(
            order=order,
            menu_item=p.ovqat,
            quantity=p.quantity,
            unit_price=unit_price,
        )
        
        order.total_price = total_price
        order.save()
        cart_items.delete()
        return order
    
@transaction.atomic    
def assign_order_to_courier(order_id, courier):
        if courier.position != 'courier':
            raise ValueError("This work is not related to you.")
        order = Order.objects.select_for_update().get(id=order_id)
        
        if courier.filial != order.branch:
            raise ValueError("You\'re not the courier of the related branch")
                        
        if order.courier is not None:
            raise ValueError('This order was taken by another employee.')       
        elif order.status != 'ready' or order.order_type != 'delivery':
            raise ValueError('This order is not ready yet.')
        else:
            order.courier = courier
            order.status = 'on_way'
            order.save()
            return order
    