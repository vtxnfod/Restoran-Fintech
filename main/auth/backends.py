from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q


class PhoneOrUsernameBackend(ModelBackend):
    """Аутентификация по телефону или логину."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        login_value = (kwargs.get("phone") or username or "").strip()
        if not login_value or not password:
            return None

        User = get_user_model()

        user = (
            User.objects.filter(Q(username=login_value) | Q(phone=login_value))
            .order_by("id")
            .first()
        )

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None