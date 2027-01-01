import uuid
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from main.auth.auth_models import OTP
from main.auth.auth_models import User


def _find_user_by_login(login_value: str):
    """Ищет пользователя по phone или username."""
    value = (login_value or "").strip()
    if not value:
        return None
    return User.objects.filter(Q(phone=value) | Q(username=value)).order_by("id").first()


def register_view(request):
    if request.method == "POST":
        phone = request.POST.get("phone", "").strip()
        username = request.POST.get("username", "").strip() or None
        name = request.POST.get("name", "").strip()
        password = request.POST.get("password", "")

        if not phone or not password:
            return render(
                request,
                "register.html",
                {"error": "Укажите номер телефона и пароль."},
            )

        if User.objects.filter(phone=phone).exists():
            return render(
                request,
                "register.html",
                {"error": "Пользователь с таким номером телефона уже существует."},
            )

        if username and User.objects.filter(username=username).exists():
            return render(
                request,
                "register.html",
                {"error": "Пользователь с таким логином уже существует."},
            )

        # Генерируем ключ сессии OTP и код (в реальном проекте код уйдёт по SMS/Telegram)
        otp_key = str(uuid.uuid4())
        code = "123456"  # Здесь подставишь генерацию случайного кода

        OTP.objects.create(
            key=otp_key,
            mobile=phone,
            by="regis",
            extra={
                "phone": phone,
                "username": username,
                "name": name,
                "password": password,
                "code": code,
            },
        )

        print(f"OTP для {phone} (regis): {code} | key={otp_key}")
        request.session["otp_key"] = otp_key
        return redirect("verify_otp")

    return render(request, "auth/register.html")


def verify_otp_view(request):
    otp_key = request.session.get("otp_key")
    if not otp_key:
        return redirect("register")

    otp = OTP.objects.filter(key=otp_key, is_expired=False, is_confirmed=False).first()
    if not otp:
        request.session.pop("otp_key", None)
        return redirect("register")

    if request.method == "POST":
        input_code = request.POST.get("code", "").strip()

        if not otp.check_time(minut=3):
            return render(
                request,
                "verify_otp.html",
                {"error": "Срок действия кода истёк."},
            )

        if otp.tries >= 3:
            otp.make_expire(conf=False)
            return render(
                request,
                "verify_otp.html",
                {"error": "Превышено количество попыток."},
            )

        expected_code = str(otp.extra.get("code", ""))
        if input_code != expected_code:
            otp.add_tries()
            return render(
                request,
                "verify_otp.html",
                {"error": "Неверный код подтверждения."},
            )

        # Код верный — подтверждаем OTP и создаём пользователя из extra
        otp.make_expire(conf=True)

        extra = otp.extra or {}
        phone = extra.get("phone") or otp.mobile
        username = extra.get("username")
        name = extra.get("name", "")
        password = extra.get("password", "")

        user, created = User.objects.get_or_create(
            phone=phone,
            defaults={
                "username": username,
                "name": name,
                "is_active": True,
            },
        )
        if created and password:
            user.set_password(password)
            user.save(update_fields=["password"])

        request.session.pop("otp_key", None)
        login(request, user)
        return redirect("home")

    return render(request, "auth/otp.html")


def login_view(request):
    if request.method == "POST":
        login_value = request.POST.get("login", "").strip()
        password = request.POST.get("password", "")

        user = _find_user_by_login(login_value)
        if user is None:
            return render(
                request,
                "login.html",
                {"error": "Неверный телефон/логин или пароль."},
            )

        # Поскольку USERNAME_FIELD = "phone", передаём в authenticate именно user.phone
        authenticated_user = authenticate(
            request,
            phone=user.phone,
            password=password,
        )
        if authenticated_user is None:
            return render(
                request,
                "auth/login.html",
                {"error": "Неверный телефон/логин или пароль."},
            )

        login(request, authenticated_user)
        return redirect("home")

    return render(request, "auth/login.html")


@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")
