from django.shortcuts import render, redirect
from .models import Category, Menu, Xodim, Branch, Savat
from .context_processors import get_session_key
from .utils import send_receipt_tg


def navbar(index=0):
    active_class_name = 'text-amber-600 border-b-2 border-amber-600 px-1 py-2 text-sm'
    not_active = 'text-gray-600 hover:text-amber-600 transition px-1 py-2 text-sm'
    links = [
        {
            'name': 'Bosh sahifa',
            'class': not_active,
            'url_name': 'home',
        },
        {
            'name': 'Biz haqimizda',
            'class': not_active,
            'url_name': 'about_us',
        },
        {
            'name': 'Menyu',
            'class': not_active,
            'url_name': 'menu',
        },
        {
            'name': 'Xodimlarimiz',
            'class': not_active,
            'url_name': 'xodimlar',
        },
        {
            'name': 'Filiallar',
            'class': not_active,
            'url_name': 'branch',
        },
        {
            'name': 'Aloqa',
            'class': not_active,
            'url_name': 'aloqa',
        },
    ]

    links[index]['class'] = active_class_name
    return links


def index(request):
    categories = Category.objects.filter(is_menu=True)
    ovqatlar = Menu.objects.filter(is_active=True)
    xodimlar = Xodim.objects.all()
    branches = Branch.objects.all()

    ctx = {
        'categories': categories,
        'ovqatlar': ovqatlar,
        'xodimlar': xodimlar,
        'branches': branches,
        'links': navbar(index=0),
    }
    return render(request, 'index.html', ctx)


def menu(request):
    categories = Category.objects.all()

    ctx = {
        'categories': categories,
        'links': navbar(index=2),
    }
    return render(request, 'menu.html', ctx)


def branch(request):
    filiallar = Branch.objects.all()

    ctx = {
        'links': navbar(index=4),
        'filiallar': filiallar,
    }
    return render(request, 'filiallar.html', ctx)


def about(request):
    ctx = {
        'links': navbar(index=1),
    }
    return render(request, 'about.html', ctx)


def xodimlar(request):
    xodimlar = Xodim.objects.all()

    ctx = {
        'links': navbar(index=3),
        'xodimlar': xodimlar,
    }
    return render(request, 'xodimlar.html', ctx)


def contact(request):
    contactlar = Branch.objects.all()

    ctx = {
        'contactlar': contactlar,
        'links': navbar(index=5),
    }
    return render(request, 'contact.html', ctx)


def savat(request):
    session_key = get_session_key(request)
    maxsulotlar = Savat.objects.filter(session_key=session_key).order_by('-id')
    abs_total = sum(x.ovqat.get_raw_price() * x.quantity for x in maxsulotlar)
    branches = Branch.objects.all()

    ctx = {
        'maxsulotlar': maxsulotlar,
        'absolute_total_price': f'{abs_total:,}',
        'with_dostavka': f'{(abs_total + 10000):,}',
        'branches': branches,
    }
    return render(request, 'savat.html', ctx)


def add_savat(request, ovqat_id):
    ovqat = Menu.objects.filter(id=ovqat_id).first()
    if not ovqat:
        return redirect('menu')

    session_key = get_session_key(request)
    savat_item, created = Savat.objects.get_or_create(
        session_key=session_key,
        ovqat=ovqat,
    )
    if not created:
        savat_item.quantity += 1
        savat_item.save()

    url = request.GET.get('url', 'savat')
    return redirect(url)


def remove_savat(request, savat_id, one_delete=0):
    session_key = get_session_key(request)
    item = Savat.objects.filter(id=savat_id, session_key=session_key).first()
    if not item:
        return redirect('savat')

    if one_delete:
        item.delete()
    else:
        item.quantity -= 1
        if item.quantity <= 0:
            item.delete()
        else:
            item.save()
    return redirect('savat')


def clear_savat(request):
    session_key = get_session_key(request)
    Savat.objects.filter(session_key=session_key).delete()
    return redirect('savat')


def order(request):
    if request.method == "POST":
        savat_items = Savat.objects.filter(session_key=get_session_key(request))

        ism = request.POST.get("ism")
        phone = request.POST.get("phone")
        address = request.POST.get("address")

        shablon = ""
        for i in savat_items:
            shablon += rf"""
Maxsulot Nomi: {i.ovqat.name}
Maxsulot Soni: {i.quantity}
Maxsulot Narxi: {i.ovqat.get_price()}
Umumiy qiymati: {i.get_total_price()}

"""

        message = rf"""
<b>Yangi Buyurtma</b>

{shablon}

<b>Buyurtmachi:</b> {ism}
<b>Phone:</b> {phone}
<b>Manzil:</b> {address}
"""

        send_receipt_tg(message)
        savat_items.delete()
        return redirect("savat")

    return redirect("savat")
