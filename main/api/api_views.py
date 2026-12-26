from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import CreateAPIView
from .permissions import IsStaffMember
from rest_framework.status import HTTP_403_FORBIDDEN


from main.api.serializers import (
    OrderCreateSerializer,
    OrderSerializer,
    ReserveSerializer,
)
from main.models import Branch, Order, Reservation, Xodim
from main.services import assign_order_to_courier, create_order_from_cart
from main.views import get_session_key

from .permissions import IsSameBranch, IsStaffMember, get_staff_profile

# Карта допустимых переходов статусов: текущий статус -> список следующих
ALLOWED_TRANSITIONS = {
    'new': ['cooking', 'cancelled'],
    'cooking': ['ready', 'cancelled'],
    'ready': ['on_way', 'completed', 'cancelled'],
    'on_way': ['completed', 'cancelled'],
    'completed': [],
    'cancelled': [],
}

# Какие целевые статусы разрешены каждой роли
ROLE_ALLOWED_STATUSES = {
    'chef': {'cooking', 'ready'},
    'conditer': {'cooking', 'ready'},
    'courier': {'on_way', 'completed'},
    'manajer': {'new', 'cooking', 'ready', 'on_way', 'completed', 'cancelled'},
}


class CreateOrderAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        valid_data = serializer.validated_data

        try:
            branch = Branch.objects.get(id=valid_data['branch_id'])
        except Branch.DoesNotExist:
            return Response(
                {'error': 'Branch not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        session_key = get_session_key(request)

        try:
            order = create_order_from_cart(
                session_key=session_key,
                branch=branch,
                customer_name=valid_data['customer_name'],
                customer_phone=valid_data['customer_phone'],
                order_type=valid_data['order_type'],
                address=valid_data.get('address'),
            )
            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_201_CREATED,
            )
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class TakeOrderAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        courier = get_staff_profile(request.user)
        if courier is None:
            return Response(
                {'error': 'No staff profile found for this user.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            order = assign_order_to_courier(order_id=order_id, courier=courier)
            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_200_OK,
            )
        except Order.DoesNotExist:
            return Response(
                {'error': 'Order not found'},
                status=status.HTTP_404_NOT_FOUND,
            )
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class CreateReservationAPIView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = ReserveSerializer
    queryset = Reservation.objects.all()



class OrderStatusUpdateView(APIView):
    permission_classes = [IsStaffMember]

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)

        # Проверяем принадлежность заказа к филиалу сотрудника
        branch_perm = IsSameBranch()
        if not branch_perm.has_object_permission(request, self, order):
            return Response(
                {'detail': 'Заказ относится к другому филиалу.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        new_status = request.data.get('status')
        valid_statuses = dict(Order._meta.get_field('status').choices)
        if new_status not in valid_statuses:
            return Response(
                {'detail': f'Неизвестный статус "{new_status}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        staff = get_staff_profile(request.user)
        if staff is None and not request.user.is_superuser:
            return Response(
                {'detail': 'Профиль сотрудника не найден.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Проверка прав по роли (для обычного сотрудника; суперюзер проходит дальше)
        if not request.user.is_superuser:
            allowed_for_role = ROLE_ALLOWED_STATUSES.get(staff.position, set())
            if new_status not in allowed_for_role:
                return Response(
                    {
                        'detail': (
                            f'Роль "{staff.position}" не может перевести '
                            f'заказ в статус "{new_status}".'
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Проверка допустимого перехода по цепочке статусов
        allowed_next = ALLOWED_TRANSITIONS.get(order.status, [])
        if new_status not in allowed_next:
            return Response(
                {
                    'detail': (
                        f'Нельзя перевести заказ из "{order.status}" '
                        f'в "{new_status}".'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Согласование статуса с типом заказа (delivery / pickup / dine_in)
        if new_status == 'on_way' and order.order_type != 'delivery':
            return Response(
                {
                    'detail': (
                        f'Статус "on_way" доступен только для доставки '
                        f'(текущий тип: "{order.order_type}").'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if (
            order.status == 'ready'
            and new_status == 'completed'
            and order.order_type == 'delivery'
        ):
            return Response(
                {
                    'detail': (
                        'Заказ с доставкой должен пройти через статус "on_way" '
                        'перед завершением.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        update_fields = ['status', 'updated_at']
        courier_changed = False

        # Назначение курьера при переводе доставки в "on_way"
        if new_status == 'on_way':
            if staff and staff.position == 'courier':
                if order.courier_id is not None and order.courier_id != staff.id:
                    return Response(
                        {'detail': 'Заказ уже закреплён за другим курьером.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                order.courier = staff
                courier_changed = True
            elif request.data.get('courier_id'):
                courier = get_object_or_404(
                    Xodim,
                    pk=request.data.get('courier_id'),
                    position='courier',
                    filial=order.branch,
                )
                order.courier = courier
                courier_changed = True
            elif order.courier is None:
                return Response(
                    {'detail': 'Для перевода в статус "on_way" нужен курьер.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if courier_changed:
            update_fields.append('courier')

        order.status = new_status
        order.save(update_fields=update_fields)

        return Response(
            {
                'id': order.id,
                'status': order.status,
                'status_display': order.get_status_display(),
                'courier_id': order.courier_id,
            },
            status=status.HTTP_200_OK,
        )


class OrderListAPIView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        staff = get_staff_profile(request.user)

        if request.user.is_superuser and staff is None:
            qs = Order.objects.exclude(status__in=['completed', 'cancelled'])
        else:
            if staff is None or not staff.filial_id:
                return Response(
                    {'detail': 'The employee does not have a branch specified.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

            qs = Order.objects.filter(branch_id=staff.filial_id)

            if staff.position in ('chef', 'conditer'):
                qs = qs.filter(status__in=['new', 'cooking', 'ready'])
            elif staff.position == 'courier':
                qs = qs.filter(
                    Q(order_type='delivery', status='ready', courier__isnull=True)
                    | Q(courier=staff, status='on_way')
                )
            elif staff.position == 'manajer':
                qs = qs.exclude(status__in=['completed', 'cancelled'])
            else:
                return Response(
                    {'detail': 'The order list is not available for your position.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        qs = (
            qs.select_related('branch', 'courier')
            .prefetch_related('items__menu_item')
            .order_by('-created_at')
        )
        return Response(OrderSerializer(qs, many=True).data, status=status.HTTP_200_OK)

        