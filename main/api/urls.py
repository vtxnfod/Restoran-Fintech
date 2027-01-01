from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from main.api.api_views import (
    CreateOrderAPIView,
    TakeOrderAPIView,
    CreateReservationAPIView,
    OrderStatusUpdateView,
    OrderListAPIView,
)

from main.api.auth_view import (
    RegisterAPIView,
    VerifyOTPAPIView,
    LoginAPIView,
    LogoutAPIView,
)

urlpatterns = [
    # JWT endpoints
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Auth & OTP endpoints (без префикса auth/)
    path('api/register/', RegisterAPIView.as_view(), name='register'),
    path('apiverify-otp/', VerifyOTPAPIView.as_view(), name='verify_otp'),
    path('api/login/', LoginAPIView.as_view(), name='login'),
    path('api/logout/', LogoutAPIView.as_view(), name='logout'),

    # Existing API endpoints
    path('orders/create/', CreateOrderAPIView.as_view()),
    path('orders/take/<int:order_id>/', TakeOrderAPIView.as_view()),
    path('reservations/create/', CreateReservationAPIView.as_view()),
    path('orders/status/<int:pk>/', OrderStatusUpdateView.as_view()),
    path('orders/', OrderListAPIView.as_view()),
]
