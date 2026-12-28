from django.contrib.auth import authenticate, get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from main.models import EmailOTP
from .serializers import (
    RegisterSerializer,
    VerifyOTPSerializer,
    LoginSerializer,
    LogoutSerializer,
)

User = get_user_model()


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Генерируем и сохраняем OTP
        code = EmailOTP.generate_code()
        EmailOTP.objects.create(user=user, code=code)

        # Здесь отправка кода (в dev-режиме просто печатаем в консоль)
        print(f"OTP для {user.username}: {code}")

        return Response(
            {"detail": "Аккаунт создан. Введите OTP-код для активации."},
            status=status.HTTP_201_CREATED,
        )


class VerifyOTPAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data['username']
        code = serializer.validated_data['code']

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({"error": "Пользователь не найден."}, status=status.HTTP_404_NOT_FOUND)

        otp = EmailOTP.objects.filter(user=user, code=code, is_used=False).last()
        if not otp:
            return Response({"error": "Неверный OTP-код."}, status=status.HTTP_400_BAD_REQUEST)

        if otp.is_expired():
            return Response({"error": "Срок действия OTP истёк."}, status=status.HTTP_400_BAD_REQUEST)

        otp.is_used = True
        otp.save()

        user.is_active = True
        user.save()

        # Сразу выдаём JWT-токены после подтверждения
        refresh = RefreshToken.for_user(user)
        return Response({
            "detail": "Аккаунт успешно подтверждён.",
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        })


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        if not user:
            return Response(
                {"error": "Неверный логин или пароль, либо аккаунт не активирован."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        })


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            token.blacklist()
            return Response({"detail": "Вы успешно вышли из системы."}, status=status.HTTP_205_RESET_CONTENT)
        except Exception:
            return Response({"error": "Невалидный или уже отозванный токен."}, status=status.HTTP_400_BAD_REQUEST)
