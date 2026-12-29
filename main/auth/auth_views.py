from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from main.models import OTP

User = get_user_model()


def _find_user_by_login(login_value: str):
    """Ищет пользователя по username или phone."""
    value = (login_value or "").strip()
    if not value:
        return None
    return User.objects.filter(Q(username=value) | Q(phone=value)).order_by("id").first()


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        phone = request.POST.get("phone", "").strip() or None
        password = request.POST.get("password", "")

        if not username or not password:
            return render(
                request,
                "register.html",
                {"error": "Укажите логин и пароль."},
            )

        if User.objects.filter(username=username).exists():
            return render(
                request,
                "register.html",
                {"error": "Пользователь с таким логином уже существует."},
            )

        if phone and User.objects.filter(phone=phone).exists():
            return render(
                request,
                "register.html",
                {"error": "Пользователь с таким номером телефона уже существует."},
            )

        user = User.objects.create_user(
            username=username,
            phone=phone,
            password=password,
            is_active=False,
            is_phone_verified=False,
        )

        otp = OTP.issue(user=user, purpose=OTP.Purpose.REGISTER, ttl_minutes=5)
        # Для локальной разработки выводим код в консоль
        print(f"OTP код для {user} (register): {otp.code}")

        request.session["pending_otp_user_id"] = user.id
        return redirect("verify_otp")

    return render(request, "register.html")


def verify_otp_view(request):
    pending_user_id = request.session.get("pending_otp_user_id")
    if not pending_user_id:
        return redirect("register")

    try:
        user = User.objects.get(id=pending_user_id)
    except User.DoesNotExist:
        request.session.pop("pending_otp_user_id", None)
        return redirect("register")

    if request.method == "POST":
        code = request.POST.get("code", "").strip()
        otp = (
            OTP.objects.filter(
                user=user,
                purpose=OTP.Purpose.REGISTER,
                is_used=False,
            )
            .order_by("-created_at")
            .first()
        )

        if not otp or otp.is_expired:
            return render(
                request,
                "verify_otp.html",
                {"error": "Код не найден или срок его действия истёк."},
            )

        if otp.attempts >= otp.max_attempts:
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            return render(
                request,
                "verify_otp.html",
                {"error": "Превышено количество попыток ввода кода."},
            )

        if code != otp.code:
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            return render(
                request,
                "verify_otp.html",
                {"error": "Неверный код подтверждения."},
            )

        otp.is_used = True
        otp.save(update_fields=["is_used"])

        user.is_active = True
        if user.phone:
            user.is_phone_verified = True
        user.save(update_fields=["is_active", "is_phone_verified"])

        request.session.pop("pending_otp_user_id", None)
        login(request, user)
        return redirect("home")

    return render(request, "verify_otp.html", {"now": timezone.now()})


def login_view(request):
    if request.method == "POST":
        login_value = request.POST.get("login", "").strip()
        password = request.POST.get("password", "")

        user = _find_user_by_login(login_value)
        if user is not None and not user.is_active:
            return render(
                request,
                "login.html",
                {"error": "Аккаунт ещё не активирован. Подтвердите OTP-код."},
            )

        # PhoneOrUsernameBackend принимает логин или номер в параметре username
        authenticated_user = authenticate(
            request,
            username=login_value,
            password=password,
        )
        if authenticated_user is None:
            return render(
                request,
                "login.html",
                {"error": "Неверный логин/телефон или пароль."},
            )

        login(request, authenticated_user)
        return redirect("home")

    return render(request, "login.html")


@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")
