from main.api.serializers import OrderCreateSerializer, OrderItemSerializer, OrderSerializer
from rest_framework.response import Response
from main.services import create_order_from_cart
from rest_framework.views import APIView
from rest_framework.status import HTTP_201_CREATED, HTTP_200_OK, HTTP_404_NOT_FOUND
from main.models import Branch, Order


class CreateOrderAPIView( APIView):
    
    def post(self,request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        valid_data = serializer.validated_data
        branch = Branch.objects.filter(id=valid_data['branch_id'])

        try:
            branch = Branch.objects.get(id=valid_data["branch_id"])
        except Branch.DoesNotExist:    
            return Response("Branch not found", status=HTTP_404_NOT_FOUND)
        
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key

        try: 
            order = create_order_from_cart(
                session_key=session_key, 
                branch=branch, 
                customer_name=valid_data['customer_name'], 
                customer_phone=valid_data['customer_phone'], 
                order_type=valid_data['order_type'],
            )
            return Response(OrderSerializer(order).data, status=HTTP_201_CREATED)
        except ValueError as e:
            return Response({'error':str(e)})
            
            
        
        

    
    


class TakeOrderAPIView(APIView):
    ...


