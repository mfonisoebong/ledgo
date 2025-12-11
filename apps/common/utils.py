import random
import re
import string

from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

User = get_user_model()


class PerPagePagination(PageNumberPagination):
    page_size = 10

    def get_paginated_response(self, data):
        return response(
            status="success",
            message="Paginated response retrieved successfully",
            data={
                "count": self.page.paginator.count,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            },
            errors=None,
            status_code=status.HTTP_200_OK,
        )


class IsSuperUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_superuser)


def regex_password(value):

    if len(value) < 8:
        raise serializers.ValidationError(
            _("Password must be at least 8 characters long.")
        )
    if not re.search(r"[A-Z]", value):
        raise serializers.ValidationError(
            _("Password must contain at least one uppercase letter.")
        )
    if not re.search(r"[a-z]", value):
        raise serializers.ValidationError(
            _("Password must contain at least one lowercase letter.")
        )
    if not re.search(r"[0-9]", value):
        raise serializers.ValidationError(
            _("Password must contain at least one digit.")
        )
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", value):
        raise serializers.ValidationError(
            _("Password must contain at least one special character.")
        )


def response(status, message, data, errors, status_code):
    data = data if data else {}
    errors = errors if errors else {}
    return Response(
        {
            "status": status,
            "message": message,
            "data": data,
            "errors": errors,
        },
        status=status_code if status_code else 200,
    )


def generate_otp(length=6):
    """Generate a random OTP of given length."""
    digits = string.digits
    otp = "".join(random.choice(digits) for _ in range(length))
    return otp
