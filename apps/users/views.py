from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.shortcuts import redirect
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.common.utils import response
from apps.users.services import GoogleAuthService

from .serializers import (
    ChangePasswordSerializer,
    CompleteSignupSerializer,
    LoginOTPVerificationSerializer,
    LoginSerializer,
    OTPVerificationSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ResendOTPSerializer,
    SetPasswordSerializer,
    UserProfileSerializer,
    UserRegistrationSerializer,
)

User = get_user_model()


class GoogleAuthViewSet(viewsets.ViewSet):

    @action(
        detail=False,
        methods=["get"],
    )
    def login(self, request):
        client_id = settings.GOOGLE_CLIENT_ID
        redirect_uri = settings.GOOGLE_REDIRECT_URI
        scope = "openid email profile"

        auth_url = (
            "https://accounts.google.com/o/oauth2/v2/auth"
            f"?response_type=code"
            f"&client_id={client_id}"
            f"&redirect_uri={redirect_uri}"
            f"&scope={scope}"
        )

        return redirect(auth_url)

    @action(
        detail=False,
        methods=["get"],
    )
    def callback(self, request):

        code = request.query_params.get("code")
        if not code:
            return response(
                status="error",
                message="Authorization code not provided.",
                data=None,
                errors={"code": "Authorization code is required."},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        token_endpoint = "https://oauth2.googleapis.com/token"
        payload = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }

        token_response = requests.post(token_endpoint, data=payload, timeout=10)
        if not token_response.ok:
            return response(
                status="error",
                message="Failed to obtain access token.",
                data=None,
                errors={"error": "Failed to exchange authorization code"},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        token_data = token_response.json()
        id_token_str = token_data.get("id_token")

        if not id_token_str:
            return response(
                status="error",
                message="ID token not found in response.",
                data=None,
                errors={"error": "ID token is required."},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            id_info = id_token.verify_oauth2_token(
                id_token_str,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID,
            )
        except ValueError as e:
            return response(
                status="error",
                message="Invalid ID token.",
                data=None,
                errors={"error": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        google_user_data = {
            "email": id_info.get("email"),
            "name": id_info.get("name", ""),
        }

        auth_service = GoogleAuthService(google_user_data)
        user, is_new, tokens = auth_service.run()

        frontend_redirect_url = settings.FRONTEND_REDIRECT_URL

        query_params = urlencode(
            {
                "access": tokens["access"],
                "refresh": tokens["refresh"],
                "email": user.email,
                "otp_verified": str(user.otp_verified).lower(),
                "new": str(is_new).lower(),
            }
        )

        redirect_url = f"{frontend_redirect_url}?{query_params}"
        return redirect(redirect_url)


class AuthViewSet(viewsets.GenericViewSet):

    @action(
        detail=False,
        methods=["post"],
        serializer_class=UserRegistrationSerializer,
    )
    def signup(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return response(
                status="success",
                message="User registered successfully.",
                data={"user": serializer.data},
                errors=None,
                status_code=status.HTTP_201_CREATED,
            )
        return response(
            status="error",
            message="User registration failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=OTPVerificationSerializer,
    )
    def verify_otp(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]

            return response(
                status="success",
                message="OTP verified successfully.",
                data={
                    "user": {
                        "first_name": user.first_name,
                        "email": user.email,
                        "otp_verified": str(user.otp_verified).lower(),
                    }
                },
                errors=None,
                status_code=status.HTTP_200_OK,
            )

        return response(
            status="error",
            message="OTP verification failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=CompleteSignupSerializer,
    )
    def complete_signup(self, request):
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():

            user = serializer.save()
            serializer.instance = user

            return response(
                status="success",
                message="User signup completed successfully.",
                data={"user": serializer.data},
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="User signup completion failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=LoginSerializer,
    )
    def login(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]

            return response(
                status="success",
                message="Login OTP sent successfully.",
                data={
                    "email": user.email,
                    "status": "pending verification",
                },
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Login Failed",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=LoginOTPVerificationSerializer,
    )
    def login_verify_otp(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]
            tokens = serializer.create_tokens(user)

            return response(
                status="success",
                message="Login successful.",
                data={
                    "tokens": tokens,
                    "user": {
                        "email": user.email,
                        "otp_verified": str(user.otp_verified).lower(),
                    },
                },
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Login OTP verification failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=PasswordResetRequestSerializer,
    )
    def password_reset_request(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return response(
                status="success",
                message="Password reset verification code sent to email.",
                data=None,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Password reset request failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=PasswordResetConfirmSerializer,
    )
    def password_reset_confirm(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]
            new_password = serializer.validated_data["new_password"]
            user.password = make_password(new_password)
            user.otp = None
            user.save(update_fields=["password", "otp"])
            return response(
                status="success",
                message="Password reset successfully.",
                data=None,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Password reset failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=ResendOTPSerializer,
    )
    def resend_otp(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return response(
                status="success",
                message="OTP resent successfully.",
                data=None,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Resend OTP failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class UserProfileViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]

    @action(
        detail=False,
        methods=["get"],
        serializer_class=UserProfileSerializer,
    )
    def get_profile(self, request):
        user = request.user
        serializer = self.get_serializer(user)
        return response(
            status="success",
            message="User profile retrieved successfully.",
            data={"user": serializer.data},
            errors=None,
            status_code=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["patch"],
        serializer_class=UserProfileSerializer,
    )
    def update_profile(self, request):
        user = request.user
        serializer = self.get_serializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return response(
                status="success",
                message="User profile updated successfully.",
                data={"user": serializer.data},
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="User profile update failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=ChangePasswordSerializer,
    )
    def change_password(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return response(
                status="success",
                message="Password changed successfully.",
                data=None,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Password change failed.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(
        detail=False,
        methods=["post"],
        serializer_class=SetPasswordSerializer,
        permission_classes=[IsAuthenticated],
    )
    def set_password(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return response(
                status="success",
                message="Password set successfully.",
                data=None,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        return response(
            status="error",
            message="Failed to set password.",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )
