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
