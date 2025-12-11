from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.emails import (
    resend_otp_via_email,
    send_login_otp_email,
    send_welcome_email,
)
from apps.common.serializers import BaseSerializer
from apps.common.utils import generate_otp, regex_password

User = get_user_model()

OTP_COOLDOWN_SECONDS = 60


class UserRegistrationSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
            "password",
            "confirm_password",
        ]

    def validate(self, attrs):
        password = attrs.get("password")
        confirm_password = attrs.get("confirm_password")

        if password != confirm_password:
            raise serializers.ValidationError(_("Passwords do not match."))

        regex_password(password)

        try:
            validate_password(password)
        except serializers.ValidationError as e:
            raise serializers.ValidationError(
                _("Password does not meet the required criteria.")
            ) from e

        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password", None)
        otp = generate_otp()
        validated_data["otp"] = otp
        validated_data["otp_generated_at"] = timezone.now()
        user = User.objects.create_user(**validated_data)
        return user


class OTPVerificationSerializer(BaseSerializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)

    def validate(self, attrs):
        email = attrs.get("email")
        otp = attrs.get("otp")

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if user.otp_generated_at:
            otp_expiry_time = user.otp_generated_at + timedelta(minutes=5)
            if timezone.now() > otp_expiry_time:
                raise serializers.ValidationError(_("OTP has expired."))

        if user.otp != otp:
            raise serializers.ValidationError(_("Invalid OTP."))

        user.otp_verified = True
        user.otp = None
        user.save(update_fields=["otp_verified", "otp"])

        attrs["user"] = user
        return attrs


class CompleteSignupSerializer(BaseSerializer):
    email = serializers.EmailField()
    company_name = serializers.CharField()
    business_type = serializers.ChoiceField(choices=User.BusinessType.choices)
    primary_currency = serializers.CharField()
    fiscal_year_start = serializers.DateField(required=True)
    tax_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    logo = serializers.ImageField(required=True)
    theme_color = serializers.CharField()
    website = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    street_address = serializers.CharField()
    country = serializers.CharField()
    city = serializers.CharField()
    subscription_plan = serializers.ChoiceField(choices=User.SubscriptionType.choices)

    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if not user.otp_verified:
            raise serializers.ValidationError(_("Please verify your OTP first."))

        self.context["user"] = user
        return value

    def save(self, **kwargs):
        user = self.context["user"]
        for field in [
            "company_name",
            "business_type",
            "primary_currency",
            "fiscal_year_start",
            "tax_id",
            "logo",
            "theme_color",
            "website",
            "street_address",
            "country",
            "city",
            "subscription_plan",
        ]:
            if field in self.validated_data:
                setattr(user, field, self.validated_data.get(field))

        user.save()

        transaction.on_commit(lambda: send_welcome_email(user))

        return user


class LoginSerializer(BaseSerializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if not user.check_password(password):
            raise serializers.ValidationError(_("Incorrect password."))

        otp = generate_otp()
        user.login_otp = otp
        user.login_otp_generated_at = timezone.now()
        user.save(update_fields=["login_otp", "login_otp_generated_at"])

        transaction.on_commit(lambda: send_login_otp_email(user, otp))

        attrs["user"] = user
        return attrs


class LoginOTPVerificationSerializer(BaseSerializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)

    def validate(self, attrs):
        email = attrs.get("email")
        otp = attrs.get("otp")

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if user.login_otp != otp:
            raise serializers.ValidationError(_("Invalid OTP."))

        if user.login_otp_generated_at:
            otp_expiry_time = user.login_otp_generated_at + timedelta(minutes=5)
            if timezone.now() > otp_expiry_time:
                raise serializers.ValidationError(_("OTP has expired."))

        user.login_otp = None
        user.login_otp_generated_at = None
        user.save(update_fields=["login_otp", "login_otp_generated_at"])

        attrs["user"] = user
        return attrs

    def create_tokens(self, user):
        refresh = RefreshToken.for_user(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class PasswordResetRequestSerializer(BaseSerializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if not user.otp_verified:
            raise serializers.ValidationError(_("Please verify your OTP first."))

        return value

    def save(self, **kwargs):
        email = self.validated_data["email"]
        user = User.objects.get(email=email)
        now = timezone.now()

        if user.last_otp_sent and now - user.last_otp_sent < timedelta(
            seconds=OTP_COOLDOWN_SECONDS
        ):
            remaining = OTP_COOLDOWN_SECONDS - int(
                (now - user.last_otp_sent).total_seconds()
            )
            raise serializers.ValidationError(
                _(f"Please wait {remaining} seconds before requesting a new OTP.")
            )

        otp = generate_otp()
        user.otp = otp
        user.last_otp_sent = now
        user.save(update_fields=["otp", "last_otp_sent"])


class PasswordResetConfirmSerializer(BaseSerializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)
    new_password = serializers.CharField(write_only=True)
    confirm_new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        otp = attrs.get("otp")
        new_password = attrs.get("new_password")
        confirm_new_password = attrs.get("confirm_new_password")

        if new_password != confirm_new_password:
            raise serializers.ValidationError(_("Passwords do not match."))

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if user.otp != otp:
            raise serializers.ValidationError(_("Invalid OTP."))

        if user.check_password(new_password):
            raise serializers.ValidationError(
                _("New password cannot be the same as the old password.")
            )

        regex_password(new_password)

        try:
            validate_password(new_password)
        except serializers.ValidationError as e:
            raise serializers.ValidationError(
                _("Password does not meet the required criteria.")
            ) from e

        attrs["user"] = user
        return attrs


class ResendOTPSerializer(BaseSerializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError(
                _("User with this email does not exist.")
            ) from exc

        if user.otp and user.otp_generated_at:
            otp_expiry_time = user.otp_generated_at + timedelta(minutes=5)
            if timezone.now() < otp_expiry_time:
                raise serializers.ValidationError(
                    _("OTP is still valid. Please wait until it expires.")
                )

        return value

    def save(self, **kwargs):
        email = self.validated_data["email"]
        user = User.objects.get(email=email)
        otp = generate_otp()
        user.otp = otp
        user.otp_generated_at = timezone.now()
        user.save(update_fields=["otp", "otp_generated_at"])

        transaction.on_commit(lambda: resend_otp_via_email(user, otp))


class UserProfileSerializer(serializers.ModelSerializer):
    date_joined = serializers.SerializerMethodField()
    email = serializers.EmailField(read_only=True)
    otp_verified = serializers.BooleanField(read_only=True)
    subscription_plan = serializers.ChoiceField(
        choices=User.SubscriptionType.choices, read_only=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "otp_verified",
            "date_joined",
            "company_name",
            "business_type",
            "primary_currency",
            "fiscal_year_start",
            "tax_id",
            "logo",
            "theme_color",
            "website",
            "street_address",
            "country",
            "city",
            "subscription_plan",
        ]

    def get_date_joined(self, obj):
        return f"{obj.created_at.strftime('%B %Y')}"

    def validate_email(self, value):
        if (
            self.instance
            and self.instance.otp_verified
            and self.instance.email != value
        ):
            raise serializers.ValidationError(
                _("Email cannot be changed after OTP verification.")
            )
        return value


class ChangePasswordSerializer(BaseSerializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        current_password = attrs.get("current_password")
        new_password = attrs.get("new_password")
        confirm_new_password = attrs.get("confirm_new_password")

        user = self.context["request"].user

        if not user.check_password(current_password):
            raise serializers.ValidationError(_("Current password is incorrect."))

        if current_password == new_password:
            raise serializers.ValidationError(
                _("New password cannot be the same as the current password.")
            )

        if new_password != confirm_new_password:
            raise serializers.ValidationError(_("Passwords do not match."))

        regex_password(new_password)

        try:
            validate_password(new_password)
        except serializers.ValidationError as e:
            raise serializers.ValidationError(
                _("Password does not meet the required criteria.")
            ) from e

        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class SetPasswordSerializer(BaseSerializer):
    new_password = serializers.CharField(write_only=True)
    confirm_new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        new_password = attrs.get("new_password")
        confirm_new_password = attrs.get("confirm_new_password")
        user = self.context["request"].user

        if user.password and user.has_usable_password():
            raise serializers.ValidationError(_("User already has a password set"))

        if new_password != confirm_new_password:
            raise serializers.ValidationError(_("Passwords do not match."))

        regex_password(new_password)

        try:
            validate_password(new_password)
        except serializers.ValidationError as e:
            raise serializers.ValidationError(
                _("Password does not meet the required criteria.")
            ) from e

        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user
