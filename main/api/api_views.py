from main.api.serializers import OrderCreateSerializer, OrderItemSerializer, OrderSerializer, ReserveSerializer
from rest_framework.response import Response
from main.services import create_order_from_cart
from rest_framework.views import APIView
from rest_framework.status import HTTP_201_CREATED, HTTP_404_NOT_FOUND, HTTP_400_BAD_REQUEST, HTTP_200_OK
from main.models import Branch, Order, Xodim, Reservation
from rest_framework.permissions import AllowAny, IsAuthenticated
from main.services import assign_order_to_courier
from main.views import get_session_key
from rest_framework.generics import CreateAPIView
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework import status
from main.models import Order, Xodim
from .permissions import IsStaffMember, IsSameBranch, get_staff_profile

ALLOWED_TRANSITIONS = {
    'new': ['cooking', 'cancelled'],
    'cooking': ['ready', 'cancelled'],
    'ready': ['on_way', 'completed', 'cancelled'],
    'on_way': ['completed', 'cancelled'],
    'completed': [],
    'cancelled': [],
}

# Какие роли какие статусы могут выставлять
ROLE_ALLOWED_STATUSES = {
    'chef': {'cooking', 'ready'},
    'conditer': {'cooking', 'ready'},
    'courier': {'on_way', 'completed'},
    'manajer': {'new', 'cooking', 'ready', 'on_way', 'completed', 'cancelled'},
}

class CreateOrderAPIView( APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self,request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        valid_data = serializer.validated_data

        try:
            branch = Branch.objects.get(id=valid_data["branch_id"])
        except Branch.DoesNotExist:    
            return Response({'error':"Branch not found"}, status=HTTP_404_NOT_FOUND)
        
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

            return Response(OrderSerializer(order).data, status=HTTP_201_CREATED)
        except ValueError as e:
            return Response({'error':str(e)}, status=HTTP_400_BAD_REQUEST)
            
        
class TakeOrderAPIView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, order_id):
        try:
            courier = request.user.staff_profile
        except Xodim.DoesNotExist:
            return Response({'error':'No courier with matching ID found'}, status=HTTP_404_NOT_FOUND)
        
        try:
            order=assign_order_to_courier(order_id=order_id, courier=courier)
            return Response(OrderSerializer(order).data, status=HTTP_200_OK)
        except Order.DoesNotExist:
            return Response({'error':'Order not found'}, status=HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({'error':str(e)}, status=HTTP_400_BAD_REQUEST)
        

class CreateReservationAPIView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = ReserveSerializer
    queryset = Reservation.objects.all()



class OrderStatusUpdateView(APIView):
    # Сначала проверяем, что пользователь вошёл и является сотрудником (или суперюзером)
    permission_classes = [IsStaffMember]

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)

        # Проверяем, что заказ относится к филиалу этого сотрудника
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

        # Проверка прав по роли сотрудника
        staff = get_staff_profile(request.user)
        if not request.user.is_superuser:
            allowed_for_role = ROLE_ALLOWED_STATUSES.get(staff.position, set())
            if new_status not in allowed_for_role:
                return Response(
                    {'detail': f'Роль "{staff.position}" не может перевести заказ в статус "{new_status}".'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Проверка допустимого перехода по цепочке статусов
        allowed_next = ALLOWED_TRANSITIONS.get(order.status, [])
        if new_status not in allowed_next:
            return Response(
                {'detail': f'Нельзя перевести заказ из "{order.status}" в "{new_status}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Особая логика для доставки: при переходе в "on_way" нужен курьер
        if new_status == 'on_way':
            if staff and staff.position == 'courier':
                order.courier = staff
            elif request.data.get('courier_id'):
                courier = get_object_or_404(
                    Xodim,
                    pk=request.data.get('courier_id'),
                    position='courier',
                    filial=order.branch,
                )
                order.courier = courier
            elif not order.courier:
                return Response(
                    {'detail': 'Для перевода в статус "on_way" нужен курьер.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        order.status = new_status
        order.save(update_fields=['status', 'courier', 'updated_at'])

        return Response(
            {
                'id': order.id,
                'status': order.status,
                'status_display': order.get_status_display(),
                'courier_id': order.courier_id,
            },
            status=status.HTTP_200_OK,
        )