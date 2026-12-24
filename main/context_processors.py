from django.core.cache import cache
from .models import Category, Branch, Savat

def get_session_key(request):
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    return session_key


def every_page(request):
    categories = cache.get_or_set(
        'global_menu_categories',
        lambda: list(Category.objects.filter(is_menu=True)),
        300,
    )

    branches = cache.get_or_set(
        'global_branches',
        lambda: list(Branch.objects.all()),
        300,
    )

    session_key = request.session.session_key
    savat_count = Savat.objects.filter(session_key=session_key).count() if session_key else 0

    return {
        'global_categories': categories,
        'global_branches': branches,
        'savat_count': savat_count,
    }
