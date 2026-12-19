from main.api.api_views import CreateOrderAPIView
from django.urls import path



urlpatterns = [
    path('orders/create/', CreateOrderAPIView.as_view())
]





