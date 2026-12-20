from main.api.api_views import CreateOrderAPIView, TakeOrderAPIView
from django.urls import path



urlpatterns = [
    path('orders/create/', CreateOrderAPIView.as_view()),
    path('orders/take/<int:order_id>/', TakeOrderAPIView.as_view())
]

