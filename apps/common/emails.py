from datetime import datetime

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def send_otp_via_email(user, otp):
    subject = "Your Ledgo Verification Code"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = user.email

    text_content = f"""
    Hi {user.first_name},

    Welcome to Ledgo — your all-in-one business companion!

    To complete your registration, please use the verification code below.
    This code is valid for 5 minutes.

    🔐 Your 6-digit code: {otp}

    If you didn't request this, you can safely ignore this message.

    Need help? Just reply to this email — we're here for you.

    Warm regards,
    The Ledgo Team
    {settings.DOMAIN_EMAIL}
    {settings.SUPPORT_EMAIL}
    """

    context = {
        "name": user.first_name,
        "otp": otp,
        "domain": settings.DOMAIN_EMAIL,
        "support_email": settings.SUPPORT_EMAIL,
        "current_year": datetime.now().year,
    }

    html_content = render_to_string("emails/otp_verification.html", context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=from_email,
        to=[recipient_list],
    )
    email.attach_alternative(html_content, "text/html")
    email.send()


def resend_otp_via_email(user, otp):
    subject = "Your Requested Verification Code from Ledgo"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = user.email

    text_content = f"""
    Hi {user.first_name},

    You have requested for an otp, please enter the 6-digit code below:

    🔐 Your Verification Code: {otp}

    This code will expire in 5 minutes. If you didn't request for this, feel free to ignore this message.

    If you didn't request this, feel free to ignore this message. No changes have been made to your account.

    Warm regards,
    The Ledgo Team
    {settings.DOMAIN_EMAIL}
    {settings.SUPPORT_EMAIL}
    """

    context = {
        "name": user.first_name,
        "otp": otp,
        "domain": settings.DOMAIN_EMAIL,
        "support_email": settings.SUPPORT_EMAIL,
        "current_year": datetime.now().year,
    }

    html_content = render_to_string("emails/otp_request.html", context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=from_email,
        to=[recipient_list],
    )
    email.attach_alternative(html_content, "text/html")
    email.send()


def send_welcome_email(user):
    subject = "You're In! Welcome to Ledgo 🎉"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = user.email

    text_content = f"""
    Hi {user.first_name},

    Your registration was successful — welcome aboard Ledgo!

    You're all set to start tracking income, logging expenses, sending invoices, and managing client relationships — all from one smart, simple app.

    Here's what you can do next:

    💼 Add your business details

    💸 Start tracking income and expenses

    🧾 Send your first professional invoice

    🎉 Set nudges for birthdays and follow-ups

    We're excited to be part of your growth journey. Let's make business simpler, together.

    Need help getting started? Reply to this email anytime.

    Cheers,
    The Ledgo Team
    {settings.DOMAIN_EMAIL}
    {settings.SUPPORT_EMAIL}
    """

    context = {
        "name": user.first_name,
        "domain": settings.DOMAIN_EMAIL,
        "support_email": settings.SUPPORT_EMAIL,
        "current_year": datetime.now().year,
    }

    html_content = render_to_string("emails/welcome_email.html", context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=from_email,
        to=[recipient_list],
    )
    email.attach_alternative(html_content, "text/html")
    email.send()


def send_login_otp_email(user, otp):
    subject = "Your Ledgo Login OTP"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = user.email

    text_content = f"""
    Hi {user.first_name},

    Your one-time password (OTP) for logging into Ledgo is:

    🔐 Your OTP Code: {otp}

    This code will expire in 5 minutes.

    If you didn't request this, please ignore this message.

    Need help? Contact us at {settings.SUPPORT_EMAIL}.

    Best regards,
    The Ledgo Team
    {settings.DOMAIN_EMAIL}
    {settings.SUPPORT_EMAIL}
    """

    context = {
        "name": user.first_name,
        "otp": otp,
        "domain": settings.DOMAIN_EMAIL,
        "support_email": settings.SUPPORT_EMAIL,
        "current_year": datetime.now().year,
    }

    html_content = render_to_string("emails/login_otp.html", context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=from_email,
        to=[recipient_list],
    )
    email.attach_alternative(html_content, "text/html")
    email.send()


def send_password_reset_otp_email(user, otp):
    subject = "Reset Your Ledgo Password"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = user.email

    text_content = f"""
    Hi {user.first_name},

    We received a request to reset your Ledgo password.

    To continue, please use the 6-digit code below to verify your identity.

    🔐 Your Verification Code: {otp}

    This code will expire in 5 minutes.

    Didn't request a password reset? No worries — just ignore this email.

    Once verified, you'll be able to create a new password and get back to business.

    Need assistance? Reply to this email and we'll help you out.

    Stay secure,
    The Ledgo Team
    """

    context = {
        "name": user.first_name,
        "otp": otp,
        "domain": settings.DOMAIN_EMAIL,
        "support_email": settings.SUPPORT_EMAIL,
        "current_year": datetime.now().year,
    }
    html_content = render_to_string("emails/password_reset_otp.html", context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=from_email,
        to=[recipient_list],
    )
    email.attach_alternative(html_content, "text/html")
    email.send()


def send_password_reset_confirmation_email(user):
    subject = "Your Ledgo Password Has Been Updated"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = user.email

    text_content = f"""
    Hi {user.first_name},

    This is a confirmation that your password was successfully changed on Ledgo.

    If you made this change, no further action is needed.
    If you did not change your password, please reset it immediately or contact us for help:

    👉 Reset Password Now: {settings.DOMAIN_EMAIL}/forgot-password

    For your security, we recommend using a strong, unique password that you haven't used elsewhere.

    Need help or have questions? We're here: {settings.SUPPORT_EMAIL}

    Stay secure,  
    The Ledgo Team
    {settings.DOMAIN_EMAIL}
    {settings.SUPPORT_EMAIL}
    """

    context = {
        "name": user.first_name,
        "support_email": settings.SUPPORT_EMAIL,
        "reset_url": f"{settings.DOMAIN_EMAIL}/forgot-password",
        "domain": settings.DOMAIN_EMAIL,
        "current_year": datetime.now().year,
    }
    html_content = render_to_string("emails/password_reset_confirmation.html", context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=from_email,
        to=[recipient_list],
    )
    email.attach_alternative(html_content, "text/html")
    email.send()
