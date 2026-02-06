from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from smartshop.models import Category, Product, UserProfile, PurchaseHistory, ProductView
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Seed database with sample data for SmartShop'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        
        # Clear existing data
        ProductView.objects.all().delete()
        PurchaseHistory.objects.all().delete()
        Product.objects.all().delete()
        Category.objects.all().delete()
        UserProfile.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        
        # Create Categories
        categories_data = [
            {'name': 'Electronics', 'description': 'Electronic devices and gadgets'},
            {'name': 'Clothing', 'description': 'Fashion and apparel'},
            {'name': 'Books', 'description': 'Books and educational materials'},
            {'name': 'Home & Garden', 'description': 'Home improvement and garden supplies'},
            {'name': 'Sports', 'description': 'Sports equipment and accessories'},
        ]
        
        categories = {}
        for cat_data in categories_data:
            category = Category.objects.create(**cat_data)
            categories[category.name] = category
            self.stdout.write(f'  Created category: {category.name}')
        
        # Create Products
        products_data = [
            # Electronics
            {'name': 'Wireless Bluetooth Headphones', 'category': 'Electronics', 'description': 'High-quality wireless headphones with noise cancellation', 'price': Decimal('79.99'), 'stock': 50},
            {'name': 'Smart Watch Pro', 'category': 'Electronics', 'description': 'Feature-rich smartwatch with health monitoring', 'price': Decimal('199.99'), 'stock': 30},
            {'name': 'Portable Power Bank', 'category': 'Electronics', 'description': '20000mAh portable charger for all devices', 'price': Decimal('45.99'), 'stock': 100},
            {'name': 'Wireless Mouse', 'category': 'Electronics', 'description': 'Ergonomic wireless mouse with precision tracking', 'price': Decimal('29.99'), 'stock': 75},
            {'name': 'USB-C Hub', 'category': 'Electronics', 'description': '7-in-1 USB-C hub for laptops', 'price': Decimal('49.99'), 'stock': 60},
            
            # Clothing
            {'name': 'Classic Cotton T-Shirt', 'category': 'Clothing', 'description': 'Comfortable 100% cotton t-shirt', 'price': Decimal('19.99'), 'stock': 200},
            {'name': 'Denim Jeans', 'category': 'Clothing', 'description': 'Classic fit denim jeans', 'price': Decimal('49.99'), 'stock': 150},
            {'name': 'Running Shoes', 'category': 'Clothing', 'description': 'Lightweight running shoes with cushioning', 'price': Decimal('89.99'), 'stock': 80},
            {'name': 'Winter Jacket', 'category': 'Clothing', 'description': 'Warm winter jacket with hood', 'price': Decimal('129.99'), 'stock': 40},
            {'name': 'Sports Cap', 'category': 'Clothing', 'description': 'Adjustable sports cap', 'price': Decimal('15.99'), 'stock': 120},
            
            # Books
            {'name': 'Python Programming Guide', 'category': 'Books', 'description': 'Comprehensive guide to Python programming', 'price': Decimal('39.99'), 'stock': 50},
            {'name': 'AI & Machine Learning', 'category': 'Books', 'description': 'Introduction to AI and ML concepts', 'price': Decimal('54.99'), 'stock': 35},
            {'name': 'Web Development Basics', 'category': 'Books', 'description': 'Learn HTML, CSS, and JavaScript', 'price': Decimal('29.99'), 'stock': 60},
            {'name': 'Data Science Handbook', 'category': 'Books', 'description': 'Essential data science techniques', 'price': Decimal('44.99'), 'stock': 45},
            {'name': 'Business Strategy', 'category': 'Books', 'description': 'Modern business strategy principles', 'price': Decimal('34.99'), 'stock': 55},
            
            # Home & Garden
            {'name': 'LED Desk Lamp', 'category': 'Home & Garden', 'description': 'Adjustable LED lamp with multiple brightness levels', 'price': Decimal('35.99'), 'stock': 70},
            {'name': 'Indoor Plant Pot Set', 'category': 'Home & Garden', 'description': 'Set of 3 ceramic plant pots', 'price': Decimal('24.99'), 'stock': 90},
            {'name': 'Cordless Vacuum', 'category': 'Home & Garden', 'description': 'Lightweight cordless vacuum cleaner', 'price': Decimal('149.99'), 'stock': 25},
            {'name': 'Smart Thermostat', 'category': 'Home & Garden', 'description': 'WiFi-enabled smart thermostat', 'price': Decimal('119.99'), 'stock': 30},
            {'name': 'Garden Tool Set', 'category': 'Home & Garden', 'description': '5-piece garden tool set', 'price': Decimal('39.99'), 'stock': 50},
            
            # Sports
            {'name': 'Yoga Mat', 'category': 'Sports', 'description': 'Non-slip yoga mat with carrying strap', 'price': Decimal('25.99'), 'stock': 100},
            {'name': 'Dumbbell Set', 'category': 'Sports', 'description': 'Adjustable dumbbell set 5-25 lbs', 'price': Decimal('89.99'), 'stock': 40},
            {'name': 'Fitness Tracker Band', 'category': 'Sports', 'description': 'Water-resistant fitness tracker', 'price': Decimal('49.99'), 'stock': 60},
            {'name': 'Tennis Racket', 'category': 'Sports', 'description': 'Professional tennis racket', 'price': Decimal('79.99'), 'stock': 35},
            {'name': 'Swimming Goggles', 'category': 'Sports', 'description': 'Anti-fog swimming goggles', 'price': Decimal('19.99'), 'stock': 80},
        ]
        
        products = []
        for prod_data in products_data:
            category = categories[prod_data.pop('category')]
            product = Product.objects.create(category=category, **prod_data)
            products.append(product)
            self.stdout.write(f'  Created product: {product.name}')
        
        # Create Sample Users with Profiles
        users_data = [
            {'username': 'john_tech', 'email': 'john@example.com', 'password': 'password123', 'preferences': 'Interested in electronics and gadgets'},
            {'username': 'sarah_fitness', 'email': 'sarah@example.com', 'password': 'password123', 'preferences': 'Loves sports and fitness equipment'},
            {'username': 'mike_reader', 'email': 'mike@example.com', 'password': 'password123', 'preferences': 'Avid reader, interested in technology books'},
            {'username': 'emma_home', 'email': 'emma@example.com', 'password': 'password123', 'preferences': 'Home decoration and garden enthusiast'},
            {'username': 'alex_style', 'email': 'alex@example.com', 'password': 'password123', 'preferences': 'Fashion conscious, likes trendy clothing'},
        ]
        
        users = []
        for user_data in users_data:
            preferences = user_data.pop('preferences')
            password = user_data.pop('password')
            user = User.objects.create_user(**user_data)
            user.set_password(password)
            user.save()
            UserProfile.objects.create(user=user, preferences=preferences)
            users.append(user)
            self.stdout.write(f'  Created user: {user.username}')
        
        # Create Purchase History (simulating user behavior)
        # John (tech enthusiast) - buys electronics
        electronics = Product.objects.filter(category__name='Electronics')
        for product in electronics[:3]:
            PurchaseHistory.objects.create(user=users[0], product=product, quantity=random.randint(1, 2))
        
        # Sarah (fitness) - buys sports items
        sports = Product.objects.filter(category__name='Sports')
        for product in sports[:3]:
            PurchaseHistory.objects.create(user=users[1], product=product, quantity=random.randint(1, 2))
        
        # Mike (reader) - buys books
        books = Product.objects.filter(category__name='Books')
        for product in books[:3]:
            PurchaseHistory.objects.create(user=users[2], product=product, quantity=1)
        
        # Emma (home) - buys home & garden
        home = Product.objects.filter(category__name='Home & Garden')
        for product in home[:3]:
            PurchaseHistory.objects.create(user=users[3], product=product, quantity=random.randint(1, 2))
        
        # Alex (style) - buys clothing
        clothing = Product.objects.filter(category__name='Clothing')
        for product in clothing[:3]:
            PurchaseHistory.objects.create(user=users[4], product=product, quantity=random.randint(1, 3))
        
        self.stdout.write('  Created purchase histories')
        
        # Create Product Views
        for user in users:
            viewed_products = random.sample(list(products), 5)
            for product in viewed_products:
                ProductView.objects.create(user=user, product=product)
        
        self.stdout.write('  Created product views')
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))
        self.stdout.write(f'  - {Category.objects.count()} categories')
        self.stdout.write(f'  - {Product.objects.count()} products')
        self.stdout.write(f'  - {User.objects.filter(is_superuser=False).count()} users')
        self.stdout.write(f'  - {PurchaseHistory.objects.count()} purchase records')
        self.stdout.write(f'  - {ProductView.objects.count()} product views')
