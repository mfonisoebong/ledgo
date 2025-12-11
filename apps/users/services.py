from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.emails import send_welcome_email

User = get_user_model()


class GoogleAuthService:

    def __init__(self, google_user_data):
        self.google_user_data = google_user_data
        self.user = None
        self.is_new = False

    def run(self):
        self._get_or_create_user()
        tokens = self._generate_tokens()
        return self.user, self.is_new, tokens

    def _get_or_create_user(self):
        email = self.google_user_data.get("email")
        full_name = self.google_user_data.get("name", "")
        splitted = full_name.split(" ")
        first_name = splitted[0] if splitted else ""
        last_name = " ".join(splitted[1:]) if len(splitted) > 1 else ""

        try:
            self.user = User.objects.get(email=email)
            self.is_new = False
        except User.DoesNotExist:
            with transaction.atomic():
                self.user = User(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    otp_verified=True,
                )
                self.user.save()

                transaction.on_commit(lambda: send_welcome_email(self.user))

            self.is_new = True

    def _generate_tokens(self):
        refresh = RefreshToken.for_user(self.user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }
