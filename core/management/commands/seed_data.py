from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from core.models import DeliveryPartner, MenuItem, Restaurant, Review

DATA = [
    ("Saravana Bhavan", "South Indian", True, 25, 20, [
        ("Tiffin", "Idli (2 pcs)", 40, True), ("Tiffin", "Masala Dosa", 90, True),
        ("Tiffin", "Ghee Pongal", 80, True), ("Meals", "Full Meals", 160, True),
        ("Beverages", "Filter Coffee", 35, True)]),
    ("Biryani Zone", "Biryani", False, 40, 40, [
        ("Biryani", "Chicken Biryani", 220, False), ("Biryani", "Mutton Biryani", 320, False),
        ("Biryani", "Veg Biryani", 160, True), ("Starters", "Chicken 65", 180, False),
        ("Desserts", "Gulab Jamun", 60, True)]),
    ("Pizza Corner", "Pizza", False, 35, 35, [
        ("Pizza", "Margherita", 249, True), ("Pizza", "Farmhouse", 349, True),
        ("Pizza", "Pepperoni", 399, False), ("Sides", "Garlic Bread", 129, True),
        ("Beverages", "Cold Coffee", 99, True)]),
    ("Dragon Wok", "Chinese", False, 30, 30, [
        ("Noodles", "Veg Hakka Noodles", 150, True), ("Noodles", "Chicken Noodles", 190, False),
        ("Rice", "Schezwan Fried Rice", 170, True), ("Starters", "Gobi Manchurian", 140, True),
        ("Starters", "Chilli Chicken", 210, False)]),
    ("Green Leaf", "Healthy", True, 20, 25, [
        ("Bowls", "Quinoa Bowl", 210, True), ("Salads", "Greek Salad", 170, True),
        ("Juices", "Watermelon Juice", 80, True), ("Wraps", "Paneer Wrap", 150, True)]),
]


class Command(BaseCommand):
    help = "Load sample restaurants, menu items, delivery partners and a demo user"

    def handle(self, *args, **opts):
        for name, cuisine, veg, t, fee, items in DATA:
            r, _ = Restaurant.objects.get_or_create(
                name=name, defaults=dict(cuisine=cuisine, is_veg=veg, delivery_time=t, delivery_fee=fee))
            for cat, iname, price, iveg in items:
                MenuItem.objects.get_or_create(
                    restaurant=r, name=iname, defaults=dict(category=cat, price=price, is_veg=iveg))
        for n, p in [("Arun", "9000000001"), ("Karthik", "9000000002")]:
            DeliveryPartner.objects.get_or_create(name=n, defaults={"phone": p})
        demo, created = User.objects.get_or_create(username="demo")
        if created:
            demo.set_password("demo12345")
            demo.save()
        for r in Restaurant.objects.all():
            if not r.reviews.exists():
                Review.objects.create(restaurant=r, user=demo, rating=4, comment="Tasty and quick delivery!")
        self.stdout.write(self.style.SUCCESS("Sample data loaded. Demo login: demo / demo12345"))
