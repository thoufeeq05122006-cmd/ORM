from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/restaurants/", views.restaurant_search, name="restaurant_search"),
    path("restaurant/<int:pk>/", views.restaurant_detail, name="restaurant_detail"),
    path("restaurant/<int:pk>/review/", views.add_review, name="add_review"),
    path("cart/", views.cart_view, name="cart"),
    path("api/cart/add/<int:item_id>/", views.cart_add, name="cart_add"),
    path("api/cart/update/<int:item_id>/<str:action>/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.order_list, name="orders"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("api/orders/<int:pk>/status/", views.order_status, name="order_status"),
    path("orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
