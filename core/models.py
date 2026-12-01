from decimal import Decimal
from django.contrib.auth.models import User
from django.db import models
from django.db.models import Avg


class Restaurant(models.Model):
    name = models.CharField(max_length=120)
    cuisine = models.CharField(max_length=80)
    city = models.CharField(max_length=80, default="Chennai")
    image_url = models.URLField(blank=True)
    delivery_time = models.PositiveIntegerField(default=30, help_text="minutes")
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2, default=30)
    is_veg = models.BooleanField(default=False)
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def avg_rating(self):
        return round(self.reviews.aggregate(a=Avg("rating"))["a"] or 0, 1)


class MenuItem(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=60, default="Main Course")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_veg = models.BooleanField(default=True)
    available = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.restaurant.name})"


class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    restaurant = models.ForeignKey(Restaurant, null=True, blank=True, on_delete=models.SET_NULL)

    @property
    def subtotal(self):
        return sum((ci.line_total for ci in self.items.select_related("item")), Decimal("0"))

    @property
    def count(self):
        return sum(ci.quantity for ci in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("cart", "item")

    @property
    def line_total(self):
        return self.item.price * self.quantity


class DeliveryPartner(models.Model):
    name = models.CharField(max_length=80)
    phone = models.CharField(max_length=15)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS = [
        ("PLACED", "Order Placed"),
        ("PREPARING", "Preparing"),
        ("OUT_FOR_DELIVERY", "Out for Delivery"),
        ("DELIVERED", "Delivered"),
        ("CANCELLED", "Cancelled"),
    ]
    PAYMENT = [("COD", "Cash on Delivery"), ("UPI", "UPI"), ("CARD", "Card")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name="orders")
    partner = models.ForeignKey(DeliveryPartner, null=True, blank=True, on_delete=models.SET_NULL)
    address = models.TextField()
    phone = models.CharField(max_length=15)
    payment_method = models.CharField(max_length=5, choices=PAYMENT, default="COD")
    status = models.CharField(max_length=20, choices=STATUS, default="PLACED")
    subtotal = models.DecimalField(max_digits=9, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2)
    total = models.DecimalField(max_digits=9, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} - {self.user.username}"

    @property
    def progress(self):
        return {"PLACED": 25, "PREPARING": 55, "OUT_FOR_DELIVERY": 80, "DELIVERED": 100, "CANCELLED": 0}[self.status]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=8, decimal_places=2)

    @property
    def line_total(self):
        return self.price * self.quantity


class Review(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
