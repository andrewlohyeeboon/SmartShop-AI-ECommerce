from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Category, Product, UserProfile, PurchaseHistory, ProductView
from .serializers import (
    CategorySerializer, ProductSerializer, UserProfileSerializer,
    PurchaseHistorySerializer, RecommendationSerializer, UserRegistrationSerializer
)
from .services import RecommendationService, SmartSearchService, DynamicDescriptionService, ReviewSummaryService


# ============== API Views ==============

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    
    def get_queryset(self):
        queryset = Product.objects.all()
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category__name__icontains=category)
        return queryset


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_recommendations(request):
    """API endpoint to get AI-powered product recommendations."""
    service = RecommendationService()
    result = service.get_recommendations_for_user(request.user)
    
    serializer = RecommendationSerializer({
        'products': result['products'],
        'reasoning': result['reasoning'],
        'source': result['source']
    })
    
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_smart_search(request):
    """API endpoint for AI-powered smart search."""
    query = request.query_params.get('q', '')
    
    if not query:
        return Response({'error': 'Query parameter "q" is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    service = SmartSearchService()
    result = service.search_products(query)
    
    serializer = ProductSerializer(result['products'], many=True)
    
    return Response({
        'products': serializer.data,
        'parsed_query': result['parsed_query'],
        'total_count': result['total_count']
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_purchase_history(request):
    """Get purchase history for the authenticated user."""
    purchases = PurchaseHistory.objects.filter(user=request.user).order_by('-purchase_date')
    serializer = PurchaseHistorySerializer(purchases, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_purchase(request):
    """Add a purchase for the authenticated user."""
    product_id = request.data.get('product_id')
    quantity = request.data.get('quantity', 1)
    
    try:
        product = Product.objects.get(id=product_id)
        if product.stock < quantity:
            return Response({'error': 'Insufficient stock'}, status=status.HTTP_400_BAD_REQUEST)
        
        purchase = PurchaseHistory.objects.create(
            user=request.user,
            product=product,
            quantity=quantity
        )
        product.stock -= quantity
        product.save()
        
        serializer = PurchaseHistorySerializer(purchase)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def record_product_view(request):
    """Record a product view for recommendation purposes."""
    product_id = request.data.get('product_id')
    
    try:
        product = Product.objects.get(id=product_id)
        ProductView.objects.create(user=request.user, product=product)
        return Response({'status': 'recorded'}, status=status.HTTP_201_CREATED)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """Register a new user."""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({'message': 'User created successfully'}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """Login user and return success status."""
    username = request.data.get('username')
    password = request.data.get('password')
    
    user = authenticate(username=username, password=password)
    if user:
        return Response({
            'message': 'Login successful',
            'user_id': user.id,
            'username': user.username
        })
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


# ============== Template Views (for Django UI) ==============

def home(request):
    """Home page showing all products."""
    products = Product.objects.all().select_related('category')
    categories = Category.objects.all()
    return render(request, 'smartshop/home.html', {
        'products': products,
        'categories': categories
    })


@login_required
def recommendations_page(request):
    """Page showing AI recommendations for logged-in user."""
    service = RecommendationService()
    result = service.get_recommendations_for_user(request.user)
    
    purchases = PurchaseHistory.objects.filter(user=request.user).select_related('product').order_by('-purchase_date')[:5]
    
    return render(request, 'smartshop/recommendations.html', {
        'recommendations': result['products'],
        'reasoning': result['reasoning'],
        'source': result['source'],
        'purchases': purchases
    })


def smart_search(request):
    """Smart Search page with AI-powered natural language search."""
    query = request.GET.get('q', '')
    results = None
    parsed_query = None
    total_count = 0
    
    if query:
        service = SmartSearchService()
        search_result = service.search_products(query)
        results = search_result['products']
        parsed_query = search_result['parsed_query']
        total_count = search_result['total_count']
    
    categories = Category.objects.all()
    
    return render(request, 'smartshop/smart_search.html', {
        'query': query,
        'results': results,
        'parsed_query': parsed_query,
        'total_count': total_count,
        'categories': categories
    })


def product_detail(request, product_id):
    """Product detail page with AI-enhanced description and review summary."""
    try:
        product = Product.objects.select_related('category').get(id=product_id)
        
        if request.user.is_authenticated:
            ProductView.objects.create(user=request.user, product=product)
        
        # Generate dynamic description
        desc_service = DynamicDescriptionService()
        dynamic_desc = desc_service.generate_description(product)
        highlights = desc_service.get_product_highlights(product)
        
        # Generate review summary
        review_service = ReviewSummaryService()
        review_summary = review_service.get_review_summary(product)
        
        # Get individual reviews
        from .models import Review
        reviews = Review.objects.filter(product=product).select_related('user')[:5]
        
        return render(request, 'smartshop/product_detail.html', {
            'product': product,
            'dynamic_description': dynamic_desc['description'],
            'description_source': dynamic_desc['source'],
            'highlights': highlights['highlights'],
            'highlights_source': highlights['source'],
            'review_summary': review_summary,
            'reviews': reviews
        })
    except Product.DoesNotExist:
        messages.error(request, 'Product not found')
        return redirect('home')


@login_required
def purchase_product(request, product_id):
    """Handle product purchase."""
    if request.method == 'POST':
        try:
            product = Product.objects.get(id=product_id)
            quantity = int(request.POST.get('quantity', 1))
            
            if product.stock >= quantity:
                PurchaseHistory.objects.create(
                    user=request.user,
                    product=product,
                    quantity=quantity
                )
                product.stock -= quantity
                product.save()
                messages.success(request, f'Successfully purchased {product.name}!')
            else:
                messages.error(request, 'Insufficient stock')
        except Product.DoesNotExist:
            messages.error(request, 'Product not found')
    
    return redirect('home')


@login_required  
def purchase_history_page(request):
    """Page showing user's purchase history."""
    purchases = PurchaseHistory.objects.filter(user=request.user).select_related('product', 'product__category').order_by('-purchase_date')
    return render(request, 'smartshop/purchase_history.html', {'purchases': purchases})


def chatbot(request):
    """Virtual Shopping Assistant page."""
    return render(request, 'smartshop/chatbot.html')


from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

@csrf_exempt
def chatbot_api(request):
    """API endpoint for chatbot messages."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '')
            conversation_history = data.get('history', [])
            
            from .services import ChatbotService
            service = ChatbotService()
            result = service.get_response(user_message, conversation_history)
            
            return JsonResponse({
                'response': result['response'],
                'source': result['source']
            })
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'POST required'}, status=405)
