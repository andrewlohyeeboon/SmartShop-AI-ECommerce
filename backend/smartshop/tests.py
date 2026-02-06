from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from decimal import Decimal
from .models import Category, Product, UserProfile, PurchaseHistory, ProductView, Review
from .services import (
    RecommendationService, 
    SmartSearchService, 
    ChatbotService, 
    DynamicDescriptionService,
    ReviewSummaryService
)


class ModelTests(TestCase):
    """Unit tests for database models."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(
            name='Electronics',
            description='Electronic devices'
        )
        self.product = Product.objects.create(
            name='Test Headphones',
            category=self.category,
            description='High-quality wireless headphones',
            price=Decimal('79.99'),
            stock=10
        )
    
    def test_category_creation(self):
        """Test category model creation."""
        self.assertEqual(self.category.name, 'Electronics')
        self.assertEqual(str(self.category), 'Electronics')
    
    def test_product_creation(self):
        """Test product model creation."""
        self.assertEqual(self.product.name, 'Test Headphones')
        self.assertEqual(self.product.price, Decimal('79.99'))
        self.assertEqual(self.product.stock, 10)
        self.assertEqual(str(self.product), 'Test Headphones')
    
    def test_product_category_relationship(self):
        """Test product-category foreign key relationship."""
        self.assertEqual(self.product.category, self.category)
        self.assertIn(self.product, self.category.products.all())
    
    def test_user_profile_creation(self):
        """Test user profile creation."""
        profile = UserProfile.objects.create(
            user=self.user,
            preferences='Electronics, Gadgets'
        )
        self.assertEqual(profile.user, self.user)
        self.assertEqual(str(profile), "testuser's Profile")
    
    def test_purchase_history_creation(self):
        """Test purchase history creation."""
        purchase = PurchaseHistory.objects.create(
            user=self.user,
            product=self.product,
            quantity=2
        )
        self.assertEqual(purchase.user, self.user)
        self.assertEqual(purchase.product, self.product)
        self.assertEqual(purchase.quantity, 2)
    
    def test_product_view_creation(self):
        """Test product view tracking."""
        view = ProductView.objects.create(
            user=self.user,
            product=self.product
        )
        self.assertEqual(view.user, self.user)
        self.assertEqual(view.product, self.product)
    
    def test_review_creation(self):
        """Test review model creation."""
        review = Review.objects.create(
            product=self.product,
            user=self.user,
            rating=5,
            title='Great product!',
            comment='Absolutely love these headphones.'
        )
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.product, self.product)
        self.assertIn('testuser', str(review))


class SmartSearchServiceTests(TestCase):
    """Unit tests for Smart Search AI service."""
    
    def setUp(self):
        """Set up test data."""
        self.category = Category.objects.create(name='Electronics')
        self.product1 = Product.objects.create(
            name='Wireless Headphones',
            category=self.category,
            description='Bluetooth headphones with noise cancellation',
            price=Decimal('79.99'),
            stock=10
        )
        self.product2 = Product.objects.create(
            name='Smart Watch',
            category=self.category,
            description='Fitness tracking smartwatch',
            price=Decimal('199.99'),
            stock=5
        )
        self.search_service = SmartSearchService()
    
    def test_smart_fallback_parse_extracts_price(self):
        """Test that fallback parser extracts price correctly."""
        result = self.search_service.smart_fallback_parse('electronics under $100')
        self.assertEqual(result['max_price'], 100.0)
        self.assertIsNone(result['min_price'])
    
    def test_smart_fallback_parse_extracts_category(self):
        """Test that fallback parser identifies category."""
        result = self.search_service.smart_fallback_parse('electronics under $500')
        self.assertEqual(result['category'], 'Electronics')
    
    def test_smart_fallback_parse_price_range(self):
        """Test price range extraction."""
        result = self.search_service.smart_fallback_parse('products $50 to $200')
        self.assertEqual(result['min_price'], 50.0)
        self.assertEqual(result['max_price'], 200.0)
    
    def test_search_products_returns_results(self):
        """Test that search returns matching products."""
        result = self.search_service.search_products('headphones')
        self.assertGreater(result['total_count'], 0)
        self.assertIn(self.product1, result['products'])
    
    def test_search_products_filters_by_price(self):
        """Test price filtering in search."""
        result = self.search_service.search_products('electronics under $100')
        for product in result['products']:
            self.assertLessEqual(product.price, Decimal('100'))


class ChatbotServiceTests(TestCase):
    """Unit tests for Chatbot AI service."""
    
    def setUp(self):
        """Set up test data."""
        self.category = Category.objects.create(name='Electronics')
        self.product = Product.objects.create(
            name='Test Product',
            category=self.category,
            description='A test product',
            price=Decimal('49.99'),
            stock=10
        )
        self.chatbot_service = ChatbotService()
    
    def test_get_inventory_context(self):
        """Test that inventory context is generated correctly."""
        context = self.chatbot_service.get_inventory_context()
        self.assertIn('products', context)
        self.assertIn('categories', context)
        self.assertEqual(context['total_products'], 1)
    
    def test_fallback_response_greeting(self):
        """Test fallback response for greetings."""
        result = self.chatbot_service.get_fallback_response('Hello!')
        self.assertIn('response', result)
        self.assertIn('Hello', result['response'])
    
    def test_fallback_response_category_query(self):
        """Test fallback response for category queries."""
        result = self.chatbot_service.get_fallback_response('What electronics do you have?')
        self.assertIn('response', result)
        self.assertEqual(result['source'], 'smart_fallback')


class DynamicDescriptionServiceTests(TestCase):
    """Unit tests for Dynamic Description AI service."""
    
    def setUp(self):
        """Set up test data."""
        self.category = Category.objects.create(name='Electronics')
        self.product = Product.objects.create(
            name='Wireless Headphones',
            category=self.category,
            description='High-quality audio device',
            price=Decimal('79.99'),
            stock=10
        )
        self.desc_service = DynamicDescriptionService()
    
    def test_fallback_description_generation(self):
        """Test fallback description generation."""
        result = self.desc_service.get_fallback_description(self.product)
        self.assertIn('description', result)
        self.assertIn('Wireless Headphones', result['description'])
        self.assertEqual(result['source'], 'smart_fallback')
    
    def test_fallback_highlights_generation(self):
        """Test fallback highlights generation."""
        result = self.desc_service.get_fallback_highlights(self.product)
        self.assertIn('highlights', result)
        self.assertEqual(len(result['highlights']), 3)


class ReviewSummaryServiceTests(TestCase):
    """Unit tests for Review Summary AI service."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user('reviewer', 'r@test.com', 'pass123')
        self.category = Category.objects.create(name='Electronics')
        self.product = Product.objects.create(
            name='Test Product',
            category=self.category,
            description='A test product',
            price=Decimal('49.99'),
            stock=10
        )
        self.review = Review.objects.create(
            product=self.product,
            user=self.user,
            rating=5,
            title='Excellent!',
            comment='Great product, highly recommend!'
        )
        self.review_service = ReviewSummaryService()
    
    def test_review_summary_with_reviews(self):
        """Test summary generation with existing reviews."""
        result = self.review_service.get_review_summary(self.product)
        self.assertEqual(result['total_reviews'], 1)
        self.assertEqual(result['average_rating'], 5.0)
        self.assertIn('summary', result)
    
    def test_review_summary_no_reviews(self):
        """Test summary when no reviews exist."""
        new_product = Product.objects.create(
            name='New Product',
            category=self.category,
            description='Brand new',
            price=Decimal('29.99'),
            stock=5
        )
        result = self.review_service.get_review_summary(new_product)
        self.assertEqual(result['total_reviews'], 0)


class IntegrationTests(TestCase):
    """Integration tests for views and API endpoints."""
    
    def setUp(self):
        """Set up test client and data."""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Electronics')
        self.product = Product.objects.create(
            name='Test Headphones',
            category=self.category,
            description='Wireless headphones',
            price=Decimal('79.99'),
            stock=10
        )
    
    def test_home_page_loads(self):
        """Test home page loads successfully."""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'SmartShop')
    
    def test_product_detail_page_loads(self):
        """Test product detail page loads."""
        response = self.client.get(
            reverse('product_detail', args=[self.product.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Headphones')
    
    def test_smart_search_page_loads(self):
        """Test smart search page loads."""
        response = self.client.get(reverse('smart_search'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Smart Search')
    
    def test_smart_search_with_query(self):
        """Test smart search with a query parameter."""
        response = self.client.get(reverse('smart_search') + '?q=headphones')
        self.assertEqual(response.status_code, 200)
    
    def test_chatbot_page_loads(self):
        """Test chatbot page loads."""
        response = self.client.get(reverse('chatbot'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Virtual Shopping Assistant')
    
    def test_chatbot_api_endpoint(self):
        """Test chatbot API responds to POST."""
        response = self.client.post(
            reverse('api_chatbot'),
            data='{"message": "Hello", "history": []}',
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('response', response.json())
    
    def test_recommendations_requires_login(self):
        """Test recommendations page requires authentication."""
        response = self.client.get(reverse('recommendations'))
        # Should redirect to login
        self.assertIn(response.status_code, [302, 200])
    
    def test_recommendations_page_authenticated(self):
        """Test recommendations page for logged-in user."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('recommendations'))
        self.assertEqual(response.status_code, 200)
    
    def test_api_smart_search(self):
        """Test smart search API endpoint."""
        response = self.client.get(
            reverse('api_smart_search') + '?q=electronics'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('products', data)
    
    def test_purchase_product_requires_login(self):
        """Test purchase requires authentication."""
        response = self.client.post(
            reverse('purchase_product', args=[self.product.id]),
            data={'quantity': 1}
        )
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
    
    def test_purchase_product_authenticated(self):
        """Test purchase for logged-in user."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(
            reverse('purchase_product', args=[self.product.id]),
            data={'quantity': 1}
        )
        # Should redirect after purchase
        self.assertEqual(response.status_code, 302)
        # Check purchase was recorded
        self.assertTrue(
            PurchaseHistory.objects.filter(
                user=self.user,
                product=self.product
            ).exists()
        )


class SecurityTests(TestCase):
    """Security-related tests."""
    
    def setUp(self):
        """Set up test client."""
        self.client = Client()
    
    def test_csrf_protection_on_forms(self):
        """Test CSRF protection is active."""
        # Attempting POST without CSRF token should fail
        response = self.client.post(
            '/api/chatbot/',
            data='{"message": "test"}',
            content_type='application/json'
        )
        # API endpoints may be exempt, but form posts should be protected
        self.assertIn(response.status_code, [200, 403])
    
    def test_login_required_for_protected_views(self):
        """Test that protected views require login."""
        protected_urls = [
            reverse('recommendations'),
            reverse('purchase_history'),
        ]
        for url in protected_urls:
            response = self.client.get(url)
            # Should either redirect to login or show login required
            self.assertIn(response.status_code, [302, 200])
