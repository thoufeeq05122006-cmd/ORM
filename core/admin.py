from django.contrib import admin
from .models import (Restaurant, MenuItem, Cart, CartItem, DeliveryPartner,
                     Order, OrderItem, Review)


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 1


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ("name", "cuisine", "city", "is_veg", "is_open", "delivery_time")
    list_filter = ("cuisine", "is_veg", "is_open", "city")
    search_fields = ("name", "cuisine")
    inlines = [MenuItemInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "restaurant", "status", "total", "created_at")
    list_filter = ("status", "payment_method")
    list_editable = ("status",)
    inlines = [OrderItemInline]


admin.site.register([MenuItem, Cart, CartItem, DeliveryPartner, Review])
