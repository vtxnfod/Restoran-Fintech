from rest_framework.permissions import BasePermission


def get_staff_profile(user):
    """Безопасно достаём профиль Xodim, если пользователь авторизован."""
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'staff_profile', None)


class IsStaffMember(BasePermission):
    """Любой авторизованный сотрудник (или суперюзер)."""
    def has_permission(self, request, view):
        if request.user and request.user.is_superuser:
            return True
        return get_staff_profile(request.user) is not None


class IsManager(BasePermission):
    """Только менеджер (manajer) или суперюзер."""
    def has_permission(self, request, view):
        if request.user and request.user.is_superuser:
            return True
        staff = get_staff_profile(request.user)
        return staff is not None and staff.position == 'manajer'


class IsChef(BasePermission):
    """Только повар (chef) или кондитер (conditer) — для кухни."""
    def has_permission(self, request, view):
        if request.user and request.user.is_superuser:
            return True
        staff = get_staff_profile(request.user)
        return staff is not None and staff.position in ('chef', 'conditer')


class IsCourier(BasePermission):
    """Только курьер (courier)."""
    def has_permission(self, request, view):
        if request.user and request.user.is_superuser:
            return True
        staff = get_staff_profile(request.user)
        return staff is not None and staff.position == 'courier'


class IsSameBranch(BasePermission):
    """
    Object-level permission: сотрудник видит/меняет только объекты своего филиала.
    Работает для моделей, у которых есть поле `branch` или `filial`.
    """
    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_superuser:
            return True
        staff = get_staff_profile(request.user)
        if not staff or not staff.filial_id:
            return False

        obj_branch = getattr(obj, 'branch', None) or getattr(obj, 'filial', None)
        return obj_branch is not None and obj_branch.id == staff.filial_id
