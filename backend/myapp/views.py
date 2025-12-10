from rest_framework import status, permissions, viewsets, generics
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db.models import Avg, Q
from django.core.mail import send_mail
from django.utils.crypto import get_random_string
from django.utils import timezone
from django.conf import settings
from .serializers import (
    UserSerializer, RegisterSerializer, ProductSerializer, 
    ReviewSerializer, OrderSerializer, OrderItemSerializer, CartItemSerializer
)
from .models import Product, Review, Order, OrderItem, CartItem, PasswordResetOTP
from .utils import send_order_confirmation_email
from django.shortcuts import redirect
import requests
import json
import uuid
import random
from datetime import timedelta

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data,
                'message': 'CONGRATULATIONS FOR SIGN UP IN HRS Foods'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        username_or_email = request.data.get('username') or request.data.get('email')
        password = request.data.get('password')
        
        if not username_or_email or not password:
            return Response({'error': 'Please provide both username/email and password'}, 
                            status=status.HTTP_400_BAD_REQUEST)
        
        # Check if input is an email (contains @)
        is_email = '@' in username_or_email
        
        # If not an email, check if it's an admin username
        if not is_email:
            from django.contrib.auth.models import User
            try:
                # Try to find a user with this username who is staff or superuser
                user_obj = User.objects.get(username=username_or_email)
                if user_obj.is_staff or user_obj.is_superuser:
                    # This is an admin username, try to authenticate
                    user = authenticate(username=username_or_email, password=password)
                    if user:
                        token, created = Token.objects.get_or_create(user=user)
                        return Response({
                            'token': token.key,
                            'user': UserSerializer(user).data,
                            'message': 'Welcome Admin to HRS Foods',
                            'is_admin': True
                        }, status=status.HTTP_200_OK)
                    else:
                        # Admin username but wrong password
                        return Response({'error': 'Invalid password for admin account'}, 
                                        status=status.HTTP_401_UNAUTHORIZED)
                else:
                    # Regular user trying to use username instead of email
                    return Response({'error': 'Please use your email address to log in'}, 
                                    status=status.HTTP_400_BAD_REQUEST)
            except User.DoesNotExist:
                # Username doesn't exist
                return Response({'error': 'Please use your email address to log in'}, 
                                status=status.HTTP_400_BAD_REQUEST)
            except User.MultipleObjectsReturned:
                # Multiple users with same username (shouldn't happen, but just in case)
                return Response({'error': 'Authentication error. Please contact support.'}, 
                                status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Handle email login (for both admin and regular users)
        user = None
        
        # First try direct authentication (in case username is actually an email)
        user = authenticate(username=username_or_email, password=password)
        
        # If that fails and input is an email, try to find the user by email
        if user is None and is_email:
            try:
                from django.contrib.auth.models import User
                # Use filter instead of get to handle multiple users with same email
                users = User.objects.filter(email=username_or_email)
                
                # If multiple users found with same email, try each one
                if users.exists():
                    for user_obj in users:
                        user = authenticate(username=user_obj.username, password=password)
                        if user:
                            break
            except Exception as e:
                print(f"Error during email authentication: {e}")
                user = None
        
        if user:
            token, created = Token.objects.get_or_create(user=user)
            
            # Check if user is admin (staff or superuser)
            is_admin = user.is_staff or user.is_superuser
            welcome_message = 'Welcome Admin to HRS Foods' if is_admin else 'Welcome to HRS Foods'
            
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data,
                'message': welcome_message,
                'is_admin': is_admin
            }, status=status.HTTP_200_OK)
        
        # If we get here, authentication failed
        if is_email:
            return Response({'error': 'Invalid email or password'}, 
                            status=status.HTTP_401_UNAUTHORIZED)
        else:
            return Response({'error': 'Please use your email address to log in'}, 
                            status=status.HTTP_400_BAD_REQUEST)

class GoogleLoginView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        # Get timestamp to force a new session
        timestamp = request.GET.get('t', '')
        
        # Redirect to Google OAuth2 authorization URL
        redirect_uri = 'http://localhost:8000/api/google/callback/'
        client_id = settings.GOOGLE_CLIENT_ID
        
        # Add prompt=select_account to force Google to show the account selection screen
        auth_url = f"https://accounts.google.com/o/oauth2/auth?response_type=code&client_id={client_id}&redirect_uri={redirect_uri}&scope=email%20profile&access_type=offline&prompt=select_account&t={timestamp}"
        return redirect(auth_url)

class GoogleCallbackView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        code = request.GET.get('code')
        if not code:
            return Response({'error': 'Authorization code not provided'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Exchange code for access token
        token_url = 'https://oauth2.googleapis.com/token'
        data = {
            'code': code,
            'client_id': settings.GOOGLE_CLIENT_ID,
            'client_secret': settings.GOOGLE_SECRET_KEY,
            'redirect_uri': 'http://localhost:8000/api/google/callback/',
            'grant_type': 'authorization_code'
        }
        
        token_response = requests.post(token_url, data=data)
        if token_response.status_code != 200:
            return Response({'error': 'Failed to obtain access token'}, status=status.HTTP_400_BAD_REQUEST)
        
        token_data = token_response.json()
        access_token = token_data.get('access_token')
        
        # Get user info with access token
        user_info_url = 'https://www.googleapis.com/oauth2/v2/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        user_info_response = requests.get(user_info_url, headers=headers)
        
        if user_info_response.status_code != 200:
            return Response({'error': 'Failed to get user info'}, status=status.HTTP_400_BAD_REQUEST)
        
        user_info = user_info_response.json()
        
        # Check if user exists, if not create a new one
        from django.contrib.auth.models import User
        
        try:
            user = User.objects.get(email=user_info['email'])
        except User.DoesNotExist:
            # Create new user
            username = f"google_{user_info['id']}"
            # Check if username exists
            if User.objects.filter(username=username).exists():
                username = f"google_{user_info['id']}_{uuid.uuid4().hex[:8]}"
                
            # Create random password for Google users
            password = uuid.uuid4().hex
            
            user = User.objects.create_user(
                username=username,
                email=user_info['email'],
                password=password,
                first_name=user_info.get('given_name', ''),
                last_name=user_info.get('family_name', '')
            )
            
            # Create user profile if needed
            # UserProfile.objects.create(user=user)
        
        # Generate token for the user
        token, created = Token.objects.get_or_create(user=user)
        
        # Check if user is admin
        is_admin = user.is_staff or user.is_superuser
        
        # Redirect to frontend with token
        frontend_url = 'http://localhost:5173'  # Your React app URL
        redirect_url = f"{frontend_url}?token={token.key}&user_id={user.id}&is_admin={str(is_admin).lower()}"
        
        return redirect(redirect_url)

class GoogleLogoutView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        # Redirect to Google's logout URL
        # This will clear the Google session
        google_logout_url = "https://accounts.google.com/logout"
        return redirect(google_logout_url)

class UserDetailView(APIView):
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

class LogoutView(APIView):
    def post(self, request):
        try:
            # Delete the token to logout
            request.user.auth_token.delete()
            return Response({'message': 'Successfully logged out.'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# Password Reset Views
class RequestPasswordResetView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response({'error': 'Please provide an email address'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # Don't reveal that the user doesn't exist for security reasons
            return Response({'message': 'If your email is registered, you will receive a password reset OTP shortly.'}, 
                           status=status.HTTP_200_OK)
        
        # Generate a 6-digit OTP
        otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        
        # Save OTP to database with expiry time (30 minutes)
        expiry_time = timezone.now() + timedelta(minutes=30)
        
        # Delete any existing OTPs for this user
        PasswordResetOTP.objects.filter(user=user).delete()
        
        # Create new OTP
        PasswordResetOTP.objects.create(
            user=user,
            otp=otp,
            expires_at=expiry_time
        )
        
        # Send OTP via email
        subject = 'HRS Foods - Password Reset OTP'
        message = f'''
        Hello {user.first_name or user.username},
        
        You have requested to reset your password for your HRS Foods account.
        
        Your OTP is: {otp}
        
        This OTP is valid for 30 minutes.
        
        If you did not request this password reset, please ignore this email.
        
        Thank you,
        HRS Foods Team
        '''
        
        try:
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,
                [email],
                fail_silently=False,
            )
        except Exception as e:
            print(f"Error sending email: {e}")
            return Response({'error': 'Failed to send OTP email. Please try again later.'}, 
                           status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response({'message': 'If your email is registered, you will receive a password reset OTP shortly.'}, 
                       status=status.HTTP_200_OK)

class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        otp = request.data.get('otp')
        
        if not email or not otp:
            return Response({'error': 'Please provide both email and OTP'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'error': 'Invalid OTP or email'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        try:
            otp_obj = PasswordResetOTP.objects.get(user=user, otp=otp)
            
            # Check if OTP is expired
            if otp_obj.expires_at < timezone.now():
                otp_obj.delete()
                return Response({'error': 'OTP has expired. Please request a new one.'}, 
                               status=status.HTTP_400_BAD_REQUEST)
            
            # Generate a temporary token for password reset
            reset_token = get_random_string(64)
            otp_obj.reset_token = reset_token
            otp_obj.save()
            
            return Response({'message': 'OTP verified successfully', 'reset_token': reset_token}, 
                           status=status.HTTP_200_OK)
            
        except PasswordResetOTP.DoesNotExist:
            return Response({'error': 'Invalid OTP or email'}, 
                           status=status.HTTP_400_BAD_REQUEST)

class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        reset_token = request.data.get('reset_token')
        new_password = request.data.get('new_password')
        confirm_password = request.data.get('confirm_password')
        
        if not all([email, reset_token, new_password, confirm_password]):
            return Response({'error': 'Please provide all required fields'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        if new_password != confirm_password:
            return Response({'error': 'Passwords do not match'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'error': 'Invalid request'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        try:
            otp_obj = PasswordResetOTP.objects.get(user=user, reset_token=reset_token)
            
            # Check if token is expired
            if otp_obj.expires_at < timezone.now():
                otp_obj.delete()
                return Response({'error': 'Reset token has expired. Please request a new OTP.'}, 
                               status=status.HTTP_400_BAD_REQUEST)
            
            # Set new password
            user.set_password(new_password)
            user.save()
            
            # Delete the OTP object
            otp_obj.delete()
            
            return Response({'message': 'Password has been reset successfully. You can now login with your new password.'}, 
                           status=status.HTTP_200_OK)
            
        except PasswordResetOTP.DoesNotExist:
            return Response({'error': 'Invalid reset token'}, 
                           status=status.HTTP_400_BAD_REQUEST)

class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        queryset = Product.objects.all()
        category = self.request.query_params.get('category')
        search = self.request.query_params.get('search')
        
        if category and category.lower() != 'all':
            queryset = queryset.filter(category=category)
        
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(description__icontains=search) |
                Q(category__icontains=search)
            )
        
        return queryset

class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Review.objects.filter(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        # Check if product exists
        product_id = request.data.get('product')
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {"error": f"Product with ID {product_id} does not exist."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # Check if user already reviewed this product
        existing_review = Review.objects.filter(user=request.user, product_id=product_id).first()
        
        if existing_review:
            # Update existing review
            serializer = self.get_serializer(existing_review, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        
        # Create new review
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class ProductReviewsView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        product_id = self.kwargs.get('product_id')
        return Review.objects.filter(product_id=product_id).order_by('-created_at')

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')
    
    def create(self, request, *args, **kwargs):
        # Extract order items from request
        items_data = request.data.pop('items', [])
        
        # Validate that all products exist
        for item in items_data:
            product_id = item.get('product')
            try:
                Product.objects.get(id=product_id)
            except Product.DoesNotExist:
                return Response(
                    {"error": f"Product with ID {product_id} does not exist."},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Create order
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save(user=request.user)
        
        # Create order items
        for item_data in items_data:
            OrderItem.objects.create(
                order=order,
                product_id=item_data['product'],
                quantity=item_data['quantity'],
                price=item_data['price']
            )
        
        # Clear user's cart after successful order
        CartItem.objects.filter(user=request.user).delete()
        
        # Send order confirmation email
        user_email = request.user.email
        customer_name = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
        contact_number = request.data.get('contactNumber', '')
        shipping_address = request.data.get('address', order.shipping_address)
        comments = request.data.get('comments', '')
        
        send_order_confirmation_email(
            order,
            user_email,
            customer_name,
            contact_number,
            shipping_address,
            comments
        )
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class CartItemViewSet(viewsets.ModelViewSet):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return CartItem.objects.filter(user=self.request.user).order_by('-added_at')
    
    def create(self, request, *args, **kwargs):
        # Check if product exists
        product_id = request.data.get('product')
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {"error": f"Product with ID {product_id} does not exist."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # Check if item already in cart
        existing_item = CartItem.objects.filter(user=request.user, product_id=product_id).first()
        
        if existing_item:
            # Update quantity
            quantity = request.data.get('quantity', 1)
            if quantity > 0:
                existing_item.quantity = quantity
                existing_item.save()
                serializer = self.get_serializer(existing_item)
                return Response(serializer.data)
            else:
                # Remove from cart if quantity is 0
                existing_item.delete()
                return Response(status=status.HTTP_204_NO_CONTENT)
        
        # Create new cart item
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
