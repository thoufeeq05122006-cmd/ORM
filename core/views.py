from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import (Cart, CartItem, DeliveryPartner, MenuItem, Order,
                     OrderItem, Restaurant, Review)


# ---------- Browse (ORM queries) ----------
def _filtered_restaurants(request):
    qs = Restaurant.objects.annotate(
        rating=Avg("reviews__rating"), review_count=Count("reviews", distinct=True)
    )
    q = request.GET.get("q", "").strip()
    cuisine = request.GET.get("cuisine", "").strip()
    sort = request.GET.get("sort", "")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(cuisine__icontains=q) | Q(items__name__icontains=q)).distinct()
    if cuisine:
        qs = qs.filter(cuisine__iexact=cuisine)
    if request.GET.get("veg") == "1":
        qs = qs.filter(is_veg=True)
    if sort == "rating":
        qs = qs.order_by("-rating")
    elif sort == "time":
        qs = qs.order_by("delivery_time")
    return qs


def home(request):
    cuisines = Restaurant.objects.values_list("cuisine", flat=True).distinct().order_by("cuisine")
    return render(request, "core/home.html", {
        "restaurants": _filtered_restaurants(request), "cuisines": cuisines,
    })


def restaurant_search(request):
    """AJAX endpoint used by the live search box on the home page."""
    data = [{
        "id": r.id, "name": r.name, "cuisine": r.cuisine, "image": r.image_url,
        "time": r.delivery_time, "fee": str(r.delivery_fee), "veg": r.is_veg,
        "open": r.is_open, "rating": round(r.rating or 0, 1), "reviews": r.review_count,
    } for r in _filtered_restaurants(request)]
    return JsonResponse({"results": data})


def restaurant_detail(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    items = restaurant.items.filter(available=True)
    if request.GET.get("veg") == "1":
        items = items.filter(is_veg=True)
    grouped = {}
    for it in items:
        grouped.setdefault(it.category, []).append(it)
    return render(request, "core/restaurant.html", {
        "restaurant": restaurant, "grouped": grouped,
        "reviews": restaurant.reviews.select_related("user")[:10],
    })


@login_required
@require_POST
def add_review(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    Review.objects.create(
        restaurant=restaurant, user=request.user,
        rating=int(request.POST.get("rating", 5)), comment=request.POST.get("comment", "")[:300],
    )
    messages.success(request, "Thanks for your review!")
    return redirect("restaurant_detail", pk=pk)


# ---------- Cart ----------
def _get_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def _cart_json(cart):
    return {
        "count": cart.count, "subtotal": str(cart.subtotal),
        "items": {ci.item_id: ci.quantity for ci in cart.items.all()},
    }


@require_POST
def cart_add(request, item_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login"}, status=401)
    item = get_object_or_404(MenuItem, pk=item_id, available=True)
    cart = _get_cart(request.user)
    if cart.restaurant_id and cart.restaurant_id != item.restaurant_id:
        if request.POST.get("replace") != "1":
            return JsonResponse({"error": "different_restaurant"}, status=409)
        cart.items.all().delete()
    cart.restaurant = item.restaurant
    cart.save()
    ci, created = CartItem.objects.get_or_create(cart=cart, item=item)
    if not created:
        ci.quantity += 1
        ci.save()
    return JsonResponse(_cart_json(cart))


@login_required
@require_POST
def cart_update(request, item_id, action):
    cart = _get_cart(request.user)
    ci = get_object_or_404(CartItem, cart=cart, item_id=item_id)
    if action == "inc":
        ci.quantity += 1
        ci.save()
    elif action == "dec":
        ci.quantity -= 1
        ci.save() if ci.quantity > 0 else ci.delete()
    elif action == "remove":
        ci.delete()
    if not cart.items.exists():
        cart.restaurant = None
        cart.save()
    data = _cart_json(cart)
    fee = cart.restaurant.delivery_fee if cart.restaurant else Decimal("0")
    data["fee"] = str(fee)
    data["total"] = str(cart.subtotal + fee)
    data["line"] = str(ci.line_total) if action != "remove" and ci.quantity > 0 else "0"
    return JsonResponse(data)


@login_required
def cart_view(request):
    cart = _get_cart(request.user)
    fee = cart.restaurant.delivery_fee if cart.restaurant else Decimal("0")
    return render(request, "core/cart.html", {
        "cart": cart, "lines": cart.items.select_related("item"),
        "fee": fee, "total": cart.subtotal + fee,
    })


@login_required
def checkout(request):
    cart = _get_cart(request.user)
    if not cart.items.exists():
        return redirect("cart")
    if request.method == "POST":
        with transaction.atomic():
            fee = cart.restaurant.delivery_fee
            subtotal = cart.subtotal
            partner = DeliveryPartner.objects.filter(is_available=True).first()
            order = Order.objects.create(
                user=request.user, restaurant=cart.restaurant, partner=partner,
                address=request.POST["address"], phone=request.POST["phone"],
                payment_method=request.POST.get("payment_method", "COD"),
                subtotal=subtotal, delivery_fee=fee, total=subtotal + fee,
            )
            OrderItem.objects.bulk_create([
                OrderItem(order=order, item=ci.item, quantity=ci.quantity, price=ci.item.price)
                for ci in cart.items.select_related("item")
            ])
            cart.items.all().delete()
            cart.restaurant = None
            cart.save()
        return redirect("order_detail", pk=order.pk)
    fee = cart.restaurant.delivery_fee
    return render(request, "core/checkout.html", {"cart": cart, "fee": fee, "total": cart.subtotal + fee})


# ---------- Orders ----------
@login_required
def order_list(request):
    return render(request, "core/orders.html", {
        "orders": request.user.orders.select_related("restaurant")
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, "core/order_detail.html", {"order": order, "lines": order.lines.select_related("item")})


@login_required
def order_status(request, pk):
    """Polled every few seconds by the tracking page."""
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return JsonResponse({"status": order.status, "label": order.get_status_display(), "progress": order.progress})


@login_required
@require_POST
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.status == "PLACED":
        order.status = "CANCELLED"
        order.save()
        messages.info(request, "Order cancelled.")
    return redirect("order_detail", pk=pk)


# ---------- Auth ----------
def signup(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("home")
    return render(request, "core/signup.html", {"form": form})
