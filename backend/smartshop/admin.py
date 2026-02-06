from django.contrib import admin
from .models import Category, Product, UserProfile, PurchaseHistory, ProductView

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'description']
    search_fields = ['name']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'category', 'price', 'stock', 'created_at']
    list_filter = ['category']
    search_fields = ['name', 'description']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'preferences']
    search_fields = ['user__username']

@admin.register(PurchaseHistory)
class PurchaseHistoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'product', 'quantity', 'purchase_date']
    list_filter = ['purchase_date']
    search_fields = ['user__username', 'product__name']

@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'product', 'viewed_at']
    list_filter = ['viewed_at']
