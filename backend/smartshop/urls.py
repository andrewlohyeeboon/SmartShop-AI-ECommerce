from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet)
router.register(r'products', views.ProductViewSet)

urlpatterns = [
    # API endpoints
    path('api/', include(router.urls)),
    path('api/recommendations/', views.get_recommendations, name='api_recommendations'),
    path('api/purchases/', views.get_purchase_history, name='api_purchases'),
    path('api/purchases/add/', views.add_purchase, name='api_add_purchase'),
    path('api/product-view/', views.record_product_view, name='api_product_view'),
    path('api/register/', views.register_user, name='api_register'),
    path('api/login/', views.login_user, name='api_login'),
    path('api/smart-search/', views.api_smart_search, name='api_smart_search'),
    path('api/chatbot/', views.chatbot_api, name='api_chatbot'),
    
    # Template views
    path('', views.home, name='home'),
    path('recommendations/', views.recommendations_page, name='recommendations'),
    path('search/', views.smart_search, name='smart_search'),
    path('chatbot/', views.chatbot, name='chatbot'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('purchase/<int:product_id>/', views.purchase_product, name='purchase_product'),
    path('purchase-history/', views.purchase_history_page, name='purchase_history'),
]
