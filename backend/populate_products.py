import os
import django
import decimal

# Set up Django environment - Updated to match your project settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')
django.setup()

from myapp.models import Product

# Sample product data matching what we have in the frontend
products_data = [
    {
        "name": "Chicken Seekh Kabab",
        "description": "Premium quality chicken seekh kababs, perfectly seasoned and ready to cook. Pack of 12 pieces.",
        "price": decimal.Decimal("12.99"),
        "category": "Premium Chicken Product",
        "stock": 50,
    },
    {
        "name": "Chicken Gola Kabab",
        "description": "Delicious round chicken kababs with authentic spices. 450g pack with 15-18 pieces.",
        "price": decimal.Decimal("13.99"),
        "category": "Premium Chicken Product",
        "stock": 45,
    },
    {
        "name": "Chicken Chapli Kabab",
        "description": "Traditional flat chicken kababs with a perfect blend of spices. Pack of 8 pieces.",
        "price": decimal.Decimal("14.99"),
        "category": "Premium Chicken Product",
        "stock": 40,
    },
    {
        "name": "Chicken Kofta",
        "description": "Juicy chicken meatballs ideal for curries and appetizers. Pack of 12 pieces.",
        "price": decimal.Decimal("11.99"),
        "category": "Premium Chicken Product",
        "stock": 55,
    },
    {
        "name": "Chicken Shami Kabab",
        "description": "Tender chicken patties with lentils and spices. Pack of 12 pieces.",
        "price": decimal.Decimal("12.99"),
        "category": "Premium Chicken Product",
        "stock": 48,
    },
    {
        "name": "Chicken Nuggets",
        "description": "Crispy chicken nuggets, perfect for kids and adults. 500g pack with 22-24 pieces.",
        "price": decimal.Decimal("10.99"),
        "category": "Premium Chicken Product",
        "stock": 60,
    },
    {
        "name": "Burger Patty",
        "description": "Premium chicken burger patties for the perfect homemade burger. Available in packs of 8 or 12.",
        "price": decimal.Decimal("15.99"),
        "category": "Premium Chicken Product",
        "stock": 35,
    },
    {
        "name": "Chicken Cheese Samosa",
        "description": "Crispy samosas filled with chicken and cheese. Large size, pack of 10 pieces.",
        "price": decimal.Decimal("9.99"),
        "category": "Samosa and Roll",
        "stock": 70,
    },
    {
        "name": "Pizza Samosa",
        "description": "Innovative samosas with pizza-inspired filling. Large size, pack of 10 pieces.",
        "price": decimal.Decimal("9.99"),
        "category": "Samosa and Roll",
        "stock": 65,
    },
    {
        "name": "Kabab Roll",
        "description": "Delicious kabab rolls with our signature spices. Large size, pack of 10 pieces.",
        "price": decimal.Decimal("11.99"),
        "category": "Samosa and Roll",
        "stock": 55,
    },
    {
        "name": "French Fries",
        "description": "Crispy golden french fries, ready to cook. Available in 1kg and 2kg packs.",
        "price": decimal.Decimal("7.99"),
        "category": "Fries",
        "stock": 80,
    },
    {
        "name": "Beef Shami Kabab",
        "description": "Premium beef shami kababs with authentic spices. Pack of 12 pieces.",
        "price": decimal.Decimal("16.99"),
        "category": "Beef Special",
        "stock": 40,
    },
    {
        "name": "Beef Kofta",
        "description": "Juicy beef meatballs perfect for curries and appetizers. Pack of 12 pieces.",
        "price": decimal.Decimal("15.99"),
        "category": "Beef Special",
        "stock": 45,
    },
]

def populate_products():
    # Check if products already exist
    if Product.objects.exists():
        print("Products already exist in the database. Skipping population.")
        return
    
    # Create products
    for product_data in products_data:
        Product.objects.create(**product_data)
    
    print(f"Successfully added {len(products_data)} products to the database.")

if __name__ == "__main__":
    print("Starting product population script...")
    populate_products()
    print("Product population completed!")
