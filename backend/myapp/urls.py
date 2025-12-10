from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RegisterView, LoginView, UserDetailView, LogoutView,
    ProductViewSet, ReviewViewSet, ProductReviewsView,
    OrderViewSet, CartItemViewSet, GoogleLoginView, GoogleCallbackView,
    GoogleLogoutView, RequestPasswordResetView, VerifyOTPView, ResetPasswordView
)

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')
router.register(r'reviews', ReviewViewSet, basename='review')
router.register(r'orders', OrderViewSet, basename='order')
router.register(r'cart', CartItemViewSet, basename='cart')

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('user/', UserDetailView.as_view(), name='user-detail'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('products/<int:product_id>/reviews/', ProductReviewsView.as_view(), name='product-reviews'),
    path('google/login/', GoogleLoginView.as_view(), name='google-login'),
    path('google/callback/', GoogleCallbackView.as_view(), name='google-callback'),
    path('google/logout/', GoogleLogoutView.as_view(), name='google-logout'),
    # Password reset endpoints
    path('password/reset/request/', RequestPasswordResetView.as_view(), name='password-reset-request'),
    path('password/reset/verify-otp/', VerifyOTPView.as_view(), name='verify-otp'),
    path('password/reset/confirm/', ResetPasswordView.as_view(), name='reset-password-confirm'),
    path('', include(router.urls)),
]
