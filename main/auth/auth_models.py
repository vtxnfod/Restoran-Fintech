from datetime import timedelta
import random
from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.utils import timezone


class User(AbstractUser):
    phone = models.CharField(max_length=20, unique=True, blank=True, null=True)
    is_phone_verified = models.BooleanField(default=False)

    def __str__(self):
        return self.phone or self.username


class PhoneOrUsernameBackend(ModelBackend):
    """Аутентификация по телефону (phone) или логину (username)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        login_value = (kwargs.get("phone") or username or "").strip()
        if not login_value or not password:
            return None

        user = (
            User.objects.filter(Q(username=login_value) | Q(phone=login_value))
            .order_by("id")
            .first()
        )
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None


class OTPCode(models.Model):
    class Purpose(models.TextChoices):
        REGISTER = "register", "Registration"
        LOGIN = "login", "Login"
        RESET_PASSWORD = "reset_password", "Reset password"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="otp_codes",
    )
    code = models.CharField(max_length=6)
    purpose = models.CharField(
        max_length=20,
        choices=Purpose.choices,
        default=Purpose.REGISTER,
    )
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-created_at"]

    @classmethod
    def issue(cls, user, purpose=Purpose.REGISTER, ttl_minutes: int = 5):
        cls.objects.filter(
            user=user,
            purpose=purpose,
            is_used=False,
        ).update(is_used=True)

        code = f"{random.randint(100000, 999999)}"
        return cls.objects.create(
            user=user,
            code=code,
            purpose=purpose,
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    def can_verify(self) -> bool:
        return (
            (not self.is_used)
            and (not self.is_expired)
            and (self.attempts < self.max_attempts)
        )

    def __str__(self):
        return f"{self.user} [{self.purpose}] — {self.code}"
