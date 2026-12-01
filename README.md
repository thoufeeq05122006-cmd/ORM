# FoodRush - Django Food Delivery Platform (Zomato/Swiggy style)

Features: live search/filter, restaurant menus, veg toggle, AJAX cart, checkout,
live order tracking, reviews, admin panel, delivery partners. All data via Django ORM.

## Run in VS Code (Windows)
1. Unzip, then in VS Code: File > Open Folder > `fooddelivery`
2. Open terminal (Ctrl + `) and run:

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py makemigrations core
    python manage.py migrate
    python manage.py seed_data
    python manage.py createsuperuser
    python manage.py runserver

(macOS/Linux: `source venv/bin/activate` instead of `venv\Scripts\activate`)

3. Open http://127.0.0.1:8000  (admin: http://127.0.0.1:8000/admin)
   Demo customer: demo / demo12345

## Use a cloud database (ORM stays the same)
Create a free PostgreSQL DB (Neon / Supabase / Render), copy its connection string, then:

    # Windows PowerShell
    $env:DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
    # macOS/Linux
    export DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"

    python manage.py migrate
    python manage.py seed_data
    python manage.py runserver

Without DATABASE_URL the project uses local SQLite.

## Try the live tracking
Place an order as a customer, then open /admin > Orders and change the status.
The customer's order page updates automatically every 4 seconds.
