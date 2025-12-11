from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.common.emails import (
    send_otp_via_email,
    send_password_reset_confirmation_email,
    send_password_reset_otp_email,
    send_welcome_email,
)

User = get_user_model()


@receiver(post_save, sender=User)
def handle_user_post_save(sender, instance, created, update_fields=None, **kwargs):

    if instance.is_superuser or instance.is_staff:
        return

    if created and not instance.otp_verified:
        transaction.on_commit(lambda: send_otp_via_email(instance, instance.otp))

    elif instance.otp and instance.last_otp_sent and update_fields:
        if "last_otp_sent" in update_fields and "otp" in update_fields:
            transaction.on_commit(
                lambda: send_password_reset_otp_email(instance, instance.otp)
            )

    elif update_fields and "password" in update_fields and "otp" in update_fields:
        if not instance.otp:
            transaction.on_commit(
                lambda: send_password_reset_confirmation_email(instance)
            )
