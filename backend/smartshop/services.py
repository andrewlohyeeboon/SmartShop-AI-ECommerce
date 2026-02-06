import google.generativeai as genai
from django.conf import settings
from .models import Product, PurchaseHistory, ProductView, Category
import json
import logging
import re

logger = logging.getLogger(__name__)


class RecommendationService:
    """AI-powered recommendation service using Google Gemini API."""
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = None
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-pro')
            except Exception as e:
                logger.error(f"Failed to initialize Gemini: {e}")
    
    def get_user_context(self, user):
        """Gather user's purchase history and viewing behavior."""
        purchases = PurchaseHistory.objects.filter(user=user).select_related('product', 'product__category')
        purchased_products = [
            {
                'name': p.product.name,
                'category': p.product.category.name,
                'price': str(p.product.price),
                'quantity': p.quantity
            }
            for p in purchases
        ]
        
        views = ProductView.objects.filter(user=user).select_related('product', 'product__category')
        viewed_products = [
            {
                'name': v.product.name,
                'category': v.product.category.name
            }
            for v in views[:10]
        ]
        
        preferences = ""
        if hasattr(user, 'profile') and user.profile.preferences:
            preferences = user.profile.preferences
        
        return {
            'purchases': purchased_products,
            'views': viewed_products,
            'preferences': preferences
        }
    
    def get_available_products(self, user):
        """Get products not yet purchased by the user."""
        purchased_ids = PurchaseHistory.objects.filter(user=user).values_list('product_id', flat=True)
        available = Product.objects.exclude(id__in=purchased_ids).filter(stock__gt=0)
        return [
            {
                'id': p.id,
                'name': p.name,
                'category': p.category.name,
                'price': str(p.price),
                'description': p.description[:100]
            }
            for p in available
        ]
    
    def get_ai_recommendations(self, user):
        """Get AI-powered recommendations using Gemini API."""
        if not self.model:
            logger.warning("Gemini model not available, using fallback")
            return self.get_fallback_recommendations(user)
        
        user_context = self.get_user_context(user)
        available_products = self.get_available_products(user)
        
        if not available_products:
            return {'recommendations': [], 'reasoning': 'No new products available'}
        
        prompt = f"""
You are a smart e-commerce recommendation engine. Based on the user's behavior, recommend the best products.

USER BEHAVIOR:
- Previous Purchases: {json.dumps(user_context['purchases'], indent=2)}
- Recently Viewed: {json.dumps(user_context['views'], indent=2)}
- User Preferences: {user_context['preferences']}

AVAILABLE PRODUCTS (not yet purchased):
{json.dumps(available_products, indent=2)}

TASK:
Analyze the user's purchase history, viewing patterns, and preferences to recommend up to 5 products they would most likely want to buy.

RESPOND IN THIS EXACT JSON FORMAT ONLY (no other text):
{{
    "recommended_ids": [1, 2, 3],
    "reasoning": "Brief explanation of why these products match user preferences"
}}

Use only product IDs from the available products list.
"""
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            
            available_ids = [p['id'] for p in available_products]
            valid_ids = [id for id in result.get('recommended_ids', []) if id in available_ids]
            
            return {
                'recommendations': valid_ids[:5],
                'reasoning': result.get('reasoning', 'Based on your preferences'),
                'source': 'ai'
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response: {e}")
            return self.get_fallback_recommendations(user)
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return self.get_fallback_recommendations(user)
    
    def get_fallback_recommendations(self, user):
        """Fallback recommendation logic when AI is unavailable."""
        purchases = PurchaseHistory.objects.filter(user=user).select_related('product__category')
        category_counts = {}
        for purchase in purchases:
            cat_name = purchase.product.category.name
            category_counts[cat_name] = category_counts.get(cat_name, 0) + purchase.quantity
        
        purchased_ids = list(purchases.values_list('product_id', flat=True))
        recommendations = []
        
        if category_counts:
            sorted_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
            
            for cat_name, _ in sorted_categories:
                category_products = Product.objects.filter(
                    category__name=cat_name,
                    stock__gt=0
                ).exclude(id__in=purchased_ids)[:3]
                
                for product in category_products:
                    if product.id not in [r for r in recommendations]:
                        recommendations.append(product.id)
                        if len(recommendations) >= 5:
                            break
                
                if len(recommendations) >= 5:
                    break
        
        if len(recommendations) < 5:
            popular = Product.objects.filter(stock__gt=0).exclude(
                id__in=purchased_ids + recommendations
            ).order_by('-id')[:5-len(recommendations)]
            recommendations.extend([p.id for p in popular])
        
        return {
            'recommendations': recommendations[:5],
            'reasoning': 'Recommended based on your purchase history and popular items',
            'source': 'fallback'
        }
    
    def get_recommendations_for_user(self, user):
        """Main method to get product recommendations for a user."""
        result = self.get_ai_recommendations(user)
        
        recommended_products = Product.objects.filter(
            id__in=result['recommendations']
        ).select_related('category')
        
        product_dict = {p.id: p for p in recommended_products}
        ordered_products = [product_dict[id] for id in result['recommendations'] if id in product_dict]
        
        return {
            'products': ordered_products,
            'reasoning': result['reasoning'],
            'source': result.get('source', 'ai')
        }


class SmartSearchService:
    """
    AI-powered smart search service using Google Gemini API.
    Parses natural language queries to extract search parameters.
    """
    
    # Category keyword mappings for intelligent fallback
    CATEGORY_KEYWORDS = {
        'Electronics': ['electronics', 'electronic', 'tech', 'gadget', 'gadgets', 'device', 'devices', 
                       'laptop', 'phone', 'computer', 'headphone', 'headphones', 'speaker', 'watch', 
                       'smartwatch', 'tablet', 'camera', 'wireless', 'bluetooth', 'usb', 'charger',
                       'power bank', 'mouse', 'keyboard', 'monitor', 'tv', 'television'],
        'Clothing': ['clothing', 'clothes', 'fashion', 'wear', 'apparel', 'shirt', 'shirts', 
                    't-shirt', 'tshirt', 'pants', 'jeans', 'jacket', 'jackets', 'coat', 'dress',
                    'shoes', 'shoe', 'sneakers', 'boots', 'hat', 'cap', 'socks', 'underwear'],
        'Books': ['books', 'book', 'reading', 'read', 'novel', 'novels', 'fiction', 'nonfiction',
                 'literature', 'textbook', 'ebook', 'audiobook', 'author', 'bestseller'],
        'Home & Garden': ['home', 'garden', 'house', 'furniture', 'decor', 'decoration', 'kitchen',
                         'bathroom', 'bedroom', 'living room', 'outdoor', 'plant', 'plants', 
                         'tool', 'tools', 'appliance', 'appliances', 'lighting', 'lamp'],
        'Sports': ['sports', 'sport', 'fitness', 'exercise', 'workout', 'gym', 'athletic',
                  'running', 'yoga', 'training', 'equipment', 'ball', 'weights', 'dumbbell',
                  'treadmill', 'bike', 'bicycle', 'swimming', 'tennis', 'basketball', 'football']
    }
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = None
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-pro')
            except Exception as e:
                logger.error(f"Failed to initialize Gemini for search: {e}")
    
    def get_categories(self):
        """Get all available categories."""
        return list(Category.objects.values_list('name', flat=True))
    
    def parse_search_query(self, query):
        """
        Use AI to parse natural language search query.
        Extracts: keywords, category, min_price, max_price
        """
        if not self.model:
            return self.smart_fallback_parse(query)
        
        categories = self.get_categories()
        
        prompt = f"""
You are a search query parser for an e-commerce store. Parse the user's natural language query and extract search parameters.

AVAILABLE CATEGORIES: {json.dumps(categories)}

USER QUERY: "{query}"

TASK:
Extract search parameters from the query. Be smart about understanding user intent.

Examples:
- "laptop under $1000" -> category: Electronics, max_price: 1000, keywords: laptop
- "cheap running shoes" -> category: Clothing, max_price: 100, keywords: running shoes
- "best books for beginners" -> category: Books, keywords: beginners
- "home decor between $50 and $200" -> category: Home & Garden, min_price: 50, max_price: 200, keywords: decor

RESPOND IN THIS EXACT JSON FORMAT ONLY (no other text):
{{
    "keywords": ["keyword1", "keyword2"],
    "category": "Category Name or null",
    "min_price": null or number,
    "max_price": null or number,
    "interpreted_query": "What the user is looking for in plain English"
}}

Use category names exactly as they appear in AVAILABLE CATEGORIES, or null if no category matches.
"""
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean response
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            
            # Validate category
            if result.get('category') and result['category'] not in categories:
                result['category'] = None
            
            return {
                'keywords': result.get('keywords', [query]),
                'category': result.get('category'),
                'min_price': result.get('min_price'),
                'max_price': result.get('max_price'),
                'interpreted_query': result.get('interpreted_query', query),
                'source': 'ai'
            }
            
        except Exception as e:
            logger.error(f"Smart search parse error: {e}")
            return self.smart_fallback_parse(query)
    
    def smart_fallback_parse(self, query):
        """
        Intelligent fallback parsing when AI is unavailable.
        Uses keyword mapping to identify categories and extract prices.
        """
        query_lower = query.lower()
        words = query_lower.split()
        
        # Extract price range using regex
        max_price = None
        min_price = None
        
        # Pattern: "under $500" or "below $500" or "less than $500"
        under_match = re.search(r'(?:under|below|less than|max|up to)\s*\$?(\d+(?:\.\d{2})?)', query_lower)
        if under_match:
            max_price = float(under_match.group(1))
        
        # Pattern: "over $100" or "above $100" or "more than $100"
        over_match = re.search(r'(?:over|above|more than|min|at least)\s*\$?(\d+(?:\.\d{2})?)', query_lower)
        if over_match:
            min_price = float(over_match.group(1))
        
        # Pattern: "between $50 and $200" or "$50-$200" or "$50 to $200"
        between_match = re.search(r'\$?(\d+(?:\.\d{2})?)\s*(?:to|-|and)\s*\$?(\d+(?:\.\d{2})?)', query_lower)
        if between_match:
            min_price = float(between_match.group(1))
            max_price = float(between_match.group(2))
        
        # Find matching category
        matched_category = None
        db_categories = self.get_categories()
        
        for db_cat in db_categories:
            # Check if category keywords exist in our mapping
            if db_cat in self.CATEGORY_KEYWORDS:
                for keyword in self.CATEGORY_KEYWORDS[db_cat]:
                    if keyword in query_lower:
                        matched_category = db_cat
                        break
            # Also check direct category name match
            if db_cat.lower() in query_lower:
                matched_category = db_cat
                break
            if matched_category:
                break
        
        # Extract meaningful keywords (remove price-related and stop words)
        stop_words = {'under', 'below', 'less', 'than', 'over', 'above', 'more', 'between', 
                      'and', 'to', 'for', 'a', 'an', 'the', 'i', 'need', 'want', 'looking',
                      'find', 'show', 'me', 'get', 'buy', 'cheap', 'expensive', 'best', 'good',
                      'price', 'cost', 'budget', 'around', 'about', 'with', 'in', 'on'}
        
        clean_keywords = []
        for word in words:
            # Remove $ and numbers from consideration as keywords
            clean_word = re.sub(r'[\$,]', '', word)
            if clean_word and not clean_word.replace('.', '').isdigit() and clean_word not in stop_words:
                clean_keywords.append(clean_word)
        
        # Build interpreted query
        interpretation_parts = []
        if clean_keywords:
            interpretation_parts.append(f"Looking for {' '.join(clean_keywords)}")
        if matched_category:
            interpretation_parts.append(f"in {matched_category}")
        if min_price and max_price:
            interpretation_parts.append(f"priced between ${min_price} and ${max_price}")
        elif max_price:
            interpretation_parts.append(f"under ${max_price}")
        elif min_price:
            interpretation_parts.append(f"over ${min_price}")
        
        interpreted_query = ' '.join(interpretation_parts) if interpretation_parts else query
        
        return {
            'keywords': clean_keywords if clean_keywords else [query],
            'category': matched_category,
            'min_price': min_price,
            'max_price': max_price,
            'interpreted_query': interpreted_query,
            'source': 'smart_fallback'
        }
    
    def search_products(self, query):
        """
        Main search method. Parses query and returns matching products.
        """
        parsed = self.parse_search_query(query)
        
        # Start with all products
        products = Product.objects.filter(stock__gt=0).select_related('category')
        
        # Filter by category
        if parsed.get('category'):
            products = products.filter(category__name=parsed['category'])
        
        # Filter by price range
        if parsed.get('min_price'):
            products = products.filter(price__gte=parsed['min_price'])
        if parsed.get('max_price'):
            products = products.filter(price__lte=parsed['max_price'])
        
        # Filter by keywords (search in name and description)
        # Only apply keyword filter if no category was matched OR if we have specific product keywords
        if parsed.get('keywords') and not parsed.get('category'):
            from django.db.models import Q
            keyword_query = Q()
            for keyword in parsed['keywords']:
                keyword_query |= Q(name__icontains=keyword) | Q(description__icontains=keyword)
            products = products.filter(keyword_query)
        elif parsed.get('keywords') and parsed.get('category'):
            # If we have both category and keywords, apply keywords as additional filter
            from django.db.models import Q
            keyword_query = Q()
            for keyword in parsed['keywords']:
                # Only search non-category keywords in name/description
                if keyword.lower() not in parsed['category'].lower():
                    keyword_query |= Q(name__icontains=keyword) | Q(description__icontains=keyword)
            if keyword_query:
                products = products.filter(keyword_query)
        
        return {
            'products': products[:20],
            'parsed_query': parsed,
            'total_count': products.count()
        }


class ChatbotService:
    """
    AI-powered virtual shopping assistant using Google Gemini API.
    Maintains conversation context and knows the shop's inventory.
    """
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = None
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-pro')
            except Exception as e:
                logger.error(f"Failed to initialize Gemini for chatbot: {e}")
    
    def get_inventory_context(self):
        """Get current inventory for AI context."""
        products = Product.objects.filter(stock__gt=0).select_related('category')
        inventory = []
        for p in products:
            inventory.append({
                'id': p.id,
                'name': p.name,
                'category': p.category.name,
                'price': float(p.price),
                'description': p.description[:150],
                'in_stock': p.stock > 0
            })
        
        categories = list(Category.objects.values_list('name', flat=True))
        
        return {
            'products': inventory,
            'categories': categories,
            'total_products': len(inventory)
        }
    
    def get_response(self, user_message, conversation_history=None):
        """
        Get AI response for user message.
        Includes inventory context so AI knows what products are available.
        """
        if not self.model:
            return self.get_fallback_response(user_message)
        
        inventory = self.get_inventory_context()
        
        # Build conversation history string
        history_text = ""
        if conversation_history:
            for msg in conversation_history[-6:]:
                role = "Customer" if msg['role'] == 'user' else "Assistant"
                history_text += f"{role}: {msg['content']}\n"
        
        system_prompt = f"""You are a friendly and helpful virtual shopping assistant for SmartShop, an e-commerce store.

CURRENT INVENTORY ({inventory['total_products']} products available):
Categories: {', '.join(inventory['categories'])}

Products:
{json.dumps(inventory['products'], indent=2)}

YOUR ROLE:
1. Help customers find products they're looking for
2. Answer questions about product features, prices, and availability
3. Make personalized recommendations based on their needs
4. Be friendly, helpful, and conversational
5. If a product isn't available, suggest alternatives from the inventory
6. Always mention actual prices when discussing products

RULES:
- Only recommend products that exist in the inventory above
- Be honest if we don't have what they're looking for
- Keep responses concise but helpful (2-4 sentences usually)
- Use a warm, professional tone

CONVERSATION HISTORY:
{history_text}

Customer's new message: {user_message}

Respond helpfully:"""

        try:
            response = self.model.generate_content(system_prompt)
            return {
                'response': response.text.strip(),
                'source': 'ai'
            }
        except Exception as e:
            logger.error(f"Chatbot error: {e}")
            return self.get_fallback_response(user_message)
    
    def get_fallback_response(self, user_message):
        """Smart fallback responses when AI is unavailable."""
        user_lower = user_message.lower()
        inventory = self.get_inventory_context()
        
        # Check for product-specific queries
        for product in inventory['products']:
            if product['name'].lower() in user_lower or any(word in user_lower for word in product['name'].lower().split()):
                return {
                    'response': f"Great choice! The {product['name']} is available for ${product['price']:.2f}. {product['description'][:100]}. Would you like to know more?",
                    'source': 'smart_fallback'
                }
        
        # Check for category queries
        for category in inventory['categories']:
            if category.lower() in user_lower:
                cat_products = [p for p in inventory['products'] if p['category'] == category][:3]
                if cat_products:
                    product_list = ", ".join([f"{p['name']} (${p['price']:.2f})" for p in cat_products])
                    return {
                        'response': f"In our {category} section, we have: {product_list}. Would you like details on any of these?",
                        'source': 'smart_fallback'
                    }
        
        # Check for price queries
        if any(word in user_lower for word in ['price', 'cost', 'how much', 'cheap', 'budget', 'affordable']):
            cheap_products = sorted(inventory['products'], key=lambda x: x['price'])[:3]
            product_list = ", ".join([f"{p['name']} (${p['price']:.2f})" for p in cheap_products])
            return {
                'response': f"Looking for good deals? Here are some affordable options: {product_list}. What interests you?",
                'source': 'smart_fallback'
            }
        
        # General responses
        if any(word in user_lower for word in ['hello', 'hi', 'hey', 'greetings']):
            return {
                'response': f"Hello! Welcome to SmartShop. We have {inventory['total_products']} products across {len(inventory['categories'])} categories: {', '.join(inventory['categories'])}. How can I help you today?",
                'source': 'smart_fallback'
            }
        elif any(word in user_lower for word in ['recommend', 'suggest', 'looking for', 'need', 'want']):
            return {
                'response': f"I'd love to help! We have products in: {', '.join(inventory['categories'])}. What category interests you, or what's your budget?",
                'source': 'smart_fallback'
            }
        elif any(word in user_lower for word in ['thank', 'thanks']):
            return {
                'response': "You're welcome! Is there anything else I can help you with?",
                'source': 'smart_fallback'
            }
        else:
            return {
                'response': f"I'm here to help you shop! We have {inventory['total_products']} products in categories like {', '.join(inventory['categories'][:3])}. What are you looking for?",
                'source': 'smart_fallback'
            }


class DynamicDescriptionService:
    """
    AI-powered dynamic product description generator.
    Enhances product descriptions with engaging, customer-focused content.
    """
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = None
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-pro')
            except Exception as e:
                logger.error(f"Failed to initialize Gemini for descriptions: {e}")
    
    def generate_description(self, product):
        """Generate an enhanced product description."""
        if not self.model:
            return self.get_fallback_description(product)
        
        prompt = f"""
You are a professional e-commerce copywriter. Create an engaging, customer-focused product description.

PRODUCT DETAILS:
- Name: {product.name}
- Category: {product.category.name}
- Original Description: {product.description}
- Price: ${product.price}

TASK:
Write a compelling product description that:
1. Highlights key benefits (not just features)
2. Creates emotional appeal
3. Addresses customer needs
4. Is 2-3 sentences long
5. Sounds natural, not salesy

Respond with ONLY the description text, nothing else.
"""
        
        try:
            response = self.model.generate_content(prompt)
            return {
                'description': response.text.strip(),
                'source': 'ai'
            }
        except Exception as e:
            logger.error(f"Description generation error: {e}")
            return self.get_fallback_description(product)
    
    def get_fallback_description(self, product):
        """Generate enhanced description without AI."""
        templates = {
            'Electronics': f"Experience cutting-edge technology with the {product.name}. {product.description} Perfect for tech enthusiasts who demand quality and performance.",
            'Clothing': f"Elevate your style with the {product.name}. {product.description} Designed for comfort and fashion-forward individuals.",
            'Books': f"Expand your horizons with {product.name}. {product.description} A must-read for curious minds seeking knowledge and entertainment.",
            'Home & Garden': f"Transform your living space with the {product.name}. {product.description} Bring comfort and elegance to your home.",
            'Sports': f"Achieve your fitness goals with the {product.name}. {product.description} Built for athletes and fitness enthusiasts who never settle."
        }
        
        category_name = product.category.name
        description = templates.get(category_name, f"Discover the {product.name}. {product.description} Quality you can trust at an unbeatable price.")
        
        return {
            'description': description,
            'source': 'smart_fallback'
        }
    
    def get_product_highlights(self, product):
        """Generate product highlights/bullet points."""
        if not self.model:
            return self.get_fallback_highlights(product)
        
        prompt = f"""
Create 3 short bullet-point highlights for this product:

Product: {product.name}
Category: {product.category.name}
Description: {product.description}

Respond with exactly 3 bullet points, one per line, starting with "• ". Keep each under 10 words.
"""
        
        try:
            response = self.model.generate_content(prompt)
            lines = [line.strip() for line in response.text.strip().split('\n') if line.strip().startswith('•')]
            return {
                'highlights': lines[:3],
                'source': 'ai'
            }
        except Exception as e:
            logger.error(f"Highlights generation error: {e}")
            return self.get_fallback_highlights(product)
    
    def get_fallback_highlights(self, product):
        """Generate highlights without AI."""
        category_highlights = {
            'Electronics': ['• Premium quality components', '• Easy to use design', '• Long-lasting performance'],
            'Clothing': ['• Comfortable all-day wear', '• Stylish modern design', '• Durable materials'],
            'Books': ['• Engaging and insightful', '• Well-researched content', '• Perfect for all readers'],
            'Home & Garden': ['• Enhances your space', '• Quality craftsmanship', '• Easy maintenance'],
            'Sports': ['• Professional grade quality', '• Boosts performance', '• Built to last']
        }
        
        return {
            'highlights': category_highlights.get(product.category.name, ['• Great value', '• High quality', '• Customer favorite']),
            'source': 'smart_fallback'
        }


class ReviewSummaryService:
    """
    AI-powered review summarization service.
    Analyzes customer reviews and generates summaries with pros/cons.
    """
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = None
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-pro')
            except Exception as e:
                logger.error(f"Failed to initialize Gemini for reviews: {e}")
    
    def get_review_summary(self, product):
        """Generate AI summary of product reviews."""
        from .models import Review
        
        reviews = Review.objects.filter(product=product)
        
        if not reviews.exists():
            return {
                'summary': 'No reviews yet. Be the first to review this product!',
                'pros': [],
                'cons': [],
                'average_rating': 0,
                'total_reviews': 0,
                'sentiment': 'neutral',
                'source': 'none'
            }
        
        # Calculate stats
        total_reviews = reviews.count()
        average_rating = sum(r.rating for r in reviews) / total_reviews
        
        # Prepare review text for AI
        review_texts = []
        for r in reviews:
            review_texts.append(f"Rating: {r.rating}/5 - {r.title}: {r.comment}")
        
        if not self.model:
            return self.get_fallback_summary(reviews, average_rating, total_reviews)
        
        prompt = f"""
Analyze these customer reviews and provide a summary:

REVIEWS:
{chr(10).join(review_texts)}

TASK:
Create a helpful summary for potential buyers.

RESPOND IN THIS EXACT JSON FORMAT ONLY (no other text):
{{
    "summary": "2-3 sentence overall summary of customer sentiment",
    "pros": ["pro1", "pro2", "pro3"],
    "cons": ["con1", "con2"],
    "sentiment": "positive/negative/mixed"
}}

Keep pros and cons concise (under 8 words each). Extract real feedback from reviews.
"""
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean response
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            
            return {
                'summary': result.get('summary', 'Customers have shared their experiences.'),
                'pros': result.get('pros', [])[:5],
                'cons': result.get('cons', [])[:3],
                'average_rating': round(average_rating, 1),
                'total_reviews': total_reviews,
                'sentiment': result.get('sentiment', 'mixed'),
                'source': 'ai'
            }
            
        except Exception as e:
            logger.error(f"Review summary error: {e}")
            return self.get_fallback_summary(reviews, average_rating, total_reviews)
    
    def get_fallback_summary(self, reviews, average_rating, total_reviews):
        """Generate summary without AI."""
        # Determine sentiment based on average rating
        if average_rating >= 4.5:
            sentiment = 'positive'
            summary = f"Customers love this product! With an average of {round(average_rating, 1)} stars from {total_reviews} reviews, it's a top-rated choice."
        elif average_rating >= 3.5:
            sentiment = 'positive'
            summary = f"This product receives positive feedback with {round(average_rating, 1)} stars average. Most customers are satisfied with their purchase."
        elif average_rating >= 2.5:
            sentiment = 'mixed'
            summary = f"Customer opinions are mixed with {round(average_rating, 1)} stars average. Check individual reviews for details."
        else:
            sentiment = 'negative'
            summary = f"This product has received some critical feedback. Average rating is {round(average_rating, 1)} stars."
        
        # Extract common themes from reviews
        pros = []
        cons = []
        
        positive_keywords = ['great', 'excellent', 'amazing', 'perfect', 'love', 'best', 'fantastic', 'comfortable', 'quality']
        negative_keywords = ['bad', 'poor', 'disappointing', 'tight', 'heavy', 'slow', 'broke', 'issue', 'problem']
        
        for review in reviews:
            comment_lower = review.comment.lower()
            if review.rating >= 4:
                for keyword in positive_keywords:
                    if keyword in comment_lower:
                        if keyword == 'quality':
                            pros.append('High quality build')
                        elif keyword == 'comfortable':
                            pros.append('Comfortable to use')
                        elif keyword in ['great', 'excellent', 'amazing']:
                            pros.append('Excellent performance')
                        elif keyword == 'love':
                            pros.append('Customers love it')
                        break
            if review.rating <= 3:
                for keyword in negative_keywords:
                    if keyword in comment_lower:
                        if keyword == 'tight':
                            cons.append('May feel tight for some')
                        elif keyword == 'heavy':
                            cons.append('Slightly heavy')
                        elif keyword in ['issue', 'problem']:
                            cons.append('Some reported issues')
                        break
        
        # Remove duplicates and limit
        pros = list(dict.fromkeys(pros))[:4]
        cons = list(dict.fromkeys(cons))[:2]
        
        # Add default pros if empty
        if not pros and average_rating >= 3.5:
            pros = ['Well-reviewed by customers', 'Good value for money']
        
        return {
            'summary': summary,
            'pros': pros,
            'cons': cons if cons else ['No significant issues reported'],
            'average_rating': round(average_rating, 1),
            'total_reviews': total_reviews,
            'sentiment': sentiment,
            'source': 'smart_fallback'
        }
