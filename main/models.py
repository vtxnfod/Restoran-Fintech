from django.db import models
from django.utils.text import slugify
import re
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
import random

# Create your models here.
# Models нужна чтоб создавать базу данных, то есть SQL-таблицы
# Models работает на основе системы ORM(Object Relational Mapping)
# С помощью обычных пайтон комманд создаются SQL таблицы
# Django же работает на основе MVT(Model, view, templates)
# Class based - на основе классов 
# Function based - на основе функций

# MVT -> Model- создает дата базу
#        View- передает эту дату базу на фронтенд
#        Templates- то что выводится на экран

class Restaurant(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='restaurants')
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    telegram_bot_token = models.CharField(max_length=255, blank=True, null=True)
    telegram_chat_id = models.CharField(max_length=120, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug =  slugify(self.name)
        return super(Restaurant, self).save(*args, **kwargs)
    
    def __str__(self):
        return f'{self.name}'
    
    class Meta:
        verbose_name = 'Restaurant'
        verbose_name_plural = 'Restaurants'

class Category(models.Model):
    name = models.CharField(max_length=56)
    slug = models.CharField(max_length=56, blank=True)
    is_menu = models.BooleanField(default=True, choices=[
        (True, 'Menuda chiqadi'),
        (False, 'Menuda chiqmaydi'),
    ])
    is_active = models.BooleanField(default = True, choices=[
        (True, 'Category Faol'),
        (False, 'Category Mavjudmas')
    ])
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='categories', null=True, blank=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        return super(Category, self).save(*args, **kwargs)
    
    def __str__(self):
         return f'{self.name}'
     
    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
    
     
class Menu(models.Model):
    image = models.ImageField(upload_to='menu/')
    name = models.CharField(max_length=255)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='foods')
    is_active = models.BooleanField(default=True, choices=[
        (True, 'Ovqat sotuvda mavjud'),
        (False, 'Ovqat sotuvda mavjud emas')
    ])
    info = models.TextField()
    price = models.PositiveBigIntegerField(default = 50000)
    discount = models.SmallIntegerField(default = 0, verbose_name='Skidka (0-100%)')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='menu_items', null=True, blank=True)
    prep_time = models.PositiveSmallIntegerField(default=15, verbose_name='Время готовки (мин)')
    
    def get_raw_price(self):
        return int(self.price * (1 - self.discount / 100))
    
    def get_int_price(self):
        return f'{self.get_raw_price()}'
    
    def get_price(self):
        return self.get_int_price()
    
    def __str__(self):
             return f'{self.name}'

    class Meta:
        verbose_name = 'Ovqat'
        verbose_name_plural = 'Ovqatlar'
          
        
class Branch(models.Model):
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=100)
    start_time = models.TimeField(default='09:00:00')
    end_time = models.TimeField(default='22:00:00')
    is_24_7 = models.BooleanField(default = False,choices=[
        (True, 'Filial toxtamasdan ishlaydi'),
        (False, 'Filial toxtab ishlamaydi')
    ])
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='branches', null=True, blank=True)
    
    def get_time(self):
        return f'{self.start_time.strftime("%H:%M")}-{self.end_time.strftime("%H:%M" )}'
    
    def get_phone(self):
        if not self.phone:
            return '---'
        
        p = re.sub(r'\D', '', str(self.phone))
        if len(p) == 9:
            return f"+998 ({p[:2]}) {p[2:5]}-{p[5:7]}-{p[7:]}"
        elif len(p) == 12:
            return f"+{p[:3]} ({p[3:5]}) {p[5:8]}-{p[8:10]}-{p[10:]}"
        return p
    
    def get_int_workers(self):
        amount = self.xodimlar.count() 
        return f"{amount:,}"
    
    def get_workers(self):
        return self.get_int_workers() 
    
    def __str__(self):
             return f'{self.name}'    
    class Meta:
        verbose_name = 'Branch'
        verbose_name_plural = 'Branches'
       
        
class Xodim(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='staff_profile')
    image = models.ImageField(upload_to='xodim/')
    position = models.CharField(max_length=10, choices=[
        ('chef', 'Bosh Oshpaz(Chef)'),
        ('conditer', 'Shirinliklar ustasi'),
        ('manajer', 'Bosh Menedjer'),
        ('barmen', 'Katta Barmen'),
        ('oficiant', 'Oficiant'),
        ('farrosh', 'Tozalik xodimi'),
        ('courier','Kuryer'),
    ])
    info = models.TextField()
    exp = models.PositiveSmallIntegerField(default=3, verbose_name='Tajribasi(yillarda)')
    fio = models.CharField(max_length=255, verbose_name='FullName')
    yosh = models.PositiveSmallIntegerField(default=18)
    maosh = models.PositiveBigIntegerField(default=4_000_000)
    filial = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, related_name='xodimlar')
    
     
    def __str__(self):
        return f'{self.fio}'


    
class Savat(models.Model):
    ovqat = models.ForeignKey(Menu, on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField(default=1)
    total_price = models.PositiveIntegerField(default=0, null=True,blank=True, editable=False)
    session_key = models.CharField(max_length=40, db_index=True, null=True, blank=True)

    def get_total_price(self):
        return f"{self.total_price:,}"

    def save(self,*args, **kwargs):
        self.total_price = int(self.ovqat.get_raw_price() * self.quantity)
        return super(Savat, self).save(*args, **kwargs)

    def __str__(self):
        return f'Ovqat:{self.ovqat.name}| Total price:{self.total_price}| Quantity:{self.quantity}'
    
    class Meta:
        verbose_name = 'Savat'
        verbose_name_plural = 'Savatchadagi narsalar'
    
    
class Order(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='orders')
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='orders')
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=30)
    address = models.CharField(max_length=125, blank=True, null=True)
    order_type = models.CharField(max_length=15, choices=[
        ('delivery', 'Yetkazib berish'), 
        ('pickup', 'Olib ketish'), 
        ('dine_in', 'Zalda')])
    status = models.CharField(max_length=15, default='new', choices=[
        ('new', 'Yangi'), 
        ('cooking', 'Tayyorlanmoqda'), 
        ('ready', 'Tayyor'), 
        ('on_way', 'Yo‘lda'), 
        ('completed', 'Yakunlandi'), 
        ('cancelled', 'Bekor qilindi')])
    courier = models.ForeignKey(Xodim, on_delete=models.SET_NULL, null=True, blank=True, related_name='deliveries')
    total_price = models.PositiveBigIntegerField(default=0)
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def get_phone(self):
        if not self.customer_phone:
            return '---'
        
        p = re.sub(r'\D', '', str(self.customer_phone))
        if len(p) == 9:
            return f"+998 ({p[:2]}) {p[2:5]}-{p[5:7]}-{p[7:]}"
        elif len(p) == 12:
            return f"+{p[:3]} ({p[3:5]}) {p[5:8]}-{p[8:10]}-{p[10:]}"
        return p
    
    
    
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(Menu, on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(default=1)
    unit_price = models.PositiveBigIntegerField()
    
    def __str__(self):
        return f'{self.menu_item}'
         
    class Meta:
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
    
    
    
class Reservation(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='reservations')
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=30)
    ppl_amount = models.PositiveSmallIntegerField()
    reserve_date = models.DateField()
    reserve_time = models.TimeField()
    comment = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=15, default='reserved', choices=[
        ('reserved','Reserved'),
        ('served','Served'),   
        ('cancelled','Cancelled')     
        ])
    created_at = models.DateTimeField(auto_now_add=True)
    
    def get_phone(self):
        if not self.customer_phone:
            return '---'
        
        p = re.sub(r'\D', '', str(self.customer_phone))
        if len(p) == 9:
            return f"+998 ({p[:2]}) {p[2:5]}-{p[5:7]}-{p[7:]}"
        elif len(p) == 12:
            return f"+{p[:3]} ({p[3:5]}) {p[5:8]}-{p[8:10]}-{p[10:]}"
        return p
    
    def get_time(self):
        if self.reserve_time and self.reserve_date:
            return f"{self.reserve_time.strftime('%H:%M')} {self.reserve_date.strftime('%d.%m.%Y')}"
        # elif self.created_at:
        #     return f'{self.reserve_time.strftime("%H:%M")}{self.reserve_date.strftime("%d.%m.%Y")}'
        else:
            return "---"
    
    def __str__(self):
        return f'{self.customer_name}'
        
    class Meta:
        verbose_name = 'Reservation'
        verbose_name_plural = 'Reservations'
        
class EmailOTP(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='otps')
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=5)

    @classmethod
    def generate_code(cls):
        return f"{random.randint(100000, 999999)}"