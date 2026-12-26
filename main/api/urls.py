from main.api.api_views import (
    CreateOrderAPIView, 
    TakeOrderAPIView, 
    CreateReservationAPIView, 
    OrderStatusUpdateView,
    OrderListAPIView
    )

from django.urls import path
from rest_framework.routers import DefaultRouter



urlpatterns = [
    path('orders/create/', CreateOrderAPIView.as_view()),
    path('orders/take/<int:order_id>/', TakeOrderAPIView.as_view()),
    path('reservations/create/', CreateReservationAPIView.as_view()),
    path('orders/status/<int:pk>/', OrderStatusUpdateView.as_view()),
    path('orders/', OrderListAPIView.as_view())
]
