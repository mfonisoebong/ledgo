from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import BaseModel

from .managers import CustomUserManager


# Create your models here.
class User(AbstractBaseUser, PermissionsMixin, BaseModel):

    class BusinessType(models.TextChoices):
        RETAIL = "Retail & E-commerce", _("Retail & E-commerce")
        MANUFACTURING = "Manufacturing & Production", _("Manufacturing & Production")
        TECHNOLOGY = "Technology & Software", _("Technology & Software")
        HEALTHCARE = "Healthcare & Pharmaceuticals", _("Healthcare & Pharmaceuticals")
        FINANCE = "Financial Services & Banking", _("Financial Services & Banking")
        INSURANCE = "Insurance", _("Insurance")
        REAL_ESTATE = "Real Estate & Construction", _("Real Estate & Construction")
        HOSPITALITY = "Hospitality & Tourism", _("Hospitality & Tourism")
        TRANSPORTATION = "Transportation & Logistics", _("Transportation & Logistics")
        ENERGY = "Energy & Utilities", _("Energy & Utilities")
        AGRICULTURE = "Agriculture & Food Production", _(
            "Agriculture & Food Production"
        )
        TELECOM = "Telecommunications", _("Telecommunications")
        PROFESSIONAL = "Professional Services (Legal, Consulting, Accounting)", _(
            "Professional Services (Legal, Consulting, Accounting)"
        )
        GOVERNMENT = "Government & Public Sector", _("Government & Public Sector")
        NONPROFIT = "Nonprofit Organizations", _("Nonprofit Organizations")
        EDUCATION = "Education & Training", _("Education & Training")
        CONSUMER_GOODS = "Consumer Goods & FMCG", _("Consumer Goods & FMCG")
        STARTUPS = "Startups & Entrepreneurship", _("Startups & Entrepreneurship")
        WHOLESALE = "Wholesale & Distribution", _("Wholesale & Distribution")
        ENTERTAINMENT = "Entertainment & Media", _("Entertainment & Media")

    class SubscriptionType(models.TextChoices):
        FREE = "Free", _("Free")
        BASIC = "Basic", _("Basic")
        PRO = "Pro", _("Pro")
        ENTERPRISE = "Enterprise", _("Enterprise")

    # Basic User Information
    first_name = models.CharField(
        max_length=100, blank=True, null=True, verbose_name=_("First Name")
    )
    last_name = models.CharField(
        max_length=100, blank=True, null=True, verbose_name=_("Last Name")
    )
    email = models.EmailField(unique=True, verbose_name=_("Email Address"))

    # Business Information
    company_name = models.CharField(max_length=255, verbose_name=_("Company Name"))
    business_type = models.CharField(
        max_length=100,
        choices=BusinessType.choices,
    )
    primary_currency = models.CharField(
        max_length=50, verbose_name=_("Primary Currency")
    )
    fiscal_year_start = models.DateField(
        blank=True, null=True, verbose_name=_("Fiscal Year Start")
    )
    tax_id = models.CharField(
        max_length=100, blank=True, null=True, verbose_name=_("Tax ID")
    )

    # Branding Information
    logo = models.ImageField(
        upload_to="logos/",
        blank=True,
        null=True,
        verbose_name=_("Company Logo"),
    )
    theme_color = models.CharField(max_length=20, verbose_name=_("Theme Color"))
    website = models.URLField(blank=True, null=True, verbose_name=_("Website"))
    street_address = models.CharField(max_length=255, verbose_name=_("Street Address"))
    country = models.CharField(max_length=100, verbose_name=_("Country"))
    city = models.CharField(max_length=100, verbose_name=_("City"))

    # Subscription Information
    subscription_plan = models.CharField(
        max_length=50,
        choices=SubscriptionType.choices,
        default=SubscriptionType.FREE,
        verbose_name=_("Subscription Plan"),
    )

    # OTP Verification
    otp = models.CharField(max_length=6, blank=True, null=True, verbose_name=_("OTP"))
    otp_verified = models.BooleanField(default=False, verbose_name=_("OTP Verified"))
    otp_generated_at = models.DateTimeField(
        blank=True, null=True, verbose_name=_("OTP Generated At")
    )
    last_otp_sent = models.DateTimeField(
        blank=True, null=True, verbose_name=_("Last OTP Sent")
    )
    login_otp = models.CharField(
        max_length=6, blank=True, null=True, verbose_name=_("Login OTP")
    )
    login_otp_generated_at = models.DateTimeField(
        blank=True, null=True, verbose_name=_("Login OTP Generated At")
    )

    # User Status
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    is_staff = models.BooleanField(default=False, verbose_name=_("Is Staff"))

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
