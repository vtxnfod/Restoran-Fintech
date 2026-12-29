from django.db import transaction
from .models import Order, OrderItem, Savat

@transaction.atomic
def create_order_from_cart(session_key, branch, customer_name, customer_phone, order_type, address=None):
    cart_items = Savat.objects.filter(session_key=session_key)
    if not cart_items.exists():
        raise ValueError('Корзина пуста')

    order = Order.objects.create(
        restaurant=branch.restaurant,
        branch=branch,
        customer_name=customer_name,
        customer_phone=customer_phone,
        address=address or None,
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

    

ALLOWED_TAKE_ROLES = {'courier'}
ALLOWED_TAKE_STATUSES = {'ready'}
ALLOWED_TAKE_ORDER_TYPES = {'delivery'}


@transaction.atomic
def assign_order_to_courier(
    order_id,
    courier,
    allowed_roles=ALLOWED_TAKE_ROLES,
    allowed_statuses=ALLOWED_TAKE_STATUSES,
    allowed_order_types=ALLOWED_TAKE_ORDER_TYPES,
):
    if getattr(courier, 'position', None) not in allowed_roles:
        raise ValueError("This work is not related to you.")

    order = Order.objects.select_for_update().get(id=order_id)

    if courier.filial != order.branch:
        raise ValueError("You're not the courier of the related branch.")

    if order.courier is not None:
        raise ValueError("This order was taken by another employee.")

    if order.order_type not in allowed_order_types:
        raise ValueError("This order type cannot be assigned to a courier.")

    if order.status not in allowed_statuses:
        raise ValueError("This order is not ready yet.")

    order.courier = courier
    order.status = 'on_way'
    order.save(update_fields=['courier', 'status'])
    return order
    