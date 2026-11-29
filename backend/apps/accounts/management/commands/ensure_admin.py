import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email


class Command(BaseCommand):
    help = "Create the configured deployment administrator if one does not exist."

    def handle(self, *args, **options):
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        values = (email, username, password)
        if not any(values):
            self.stdout.write(self.style.WARNING(
                "Admin bootstrap skipped; no DJANGO_SUPERUSER_* values are set."
            ))
            return
        if not all(values):
            raise CommandError(
                "Set DJANGO_SUPERUSER_EMAIL, DJANGO_SUPERUSER_USERNAME, "
                "and DJANGO_SUPERUSER_PASSWORD together."
            )
        try:
            validate_email(email)
        except Exception as exc:
            raise CommandError("DJANGO_SUPERUSER_EMAIL must be a valid email.") from exc

        User = get_user_model()
        user = User.objects.filter(email__iexact=email).first()
        if user:
            fields = []
            for field in ("is_staff", "is_superuser"):
                if not getattr(user, field):
                    setattr(user, field, True)
                    fields.append(field)
            if hasattr(user, "is_soc_admin") and not user.is_soc_admin:
                user.is_soc_admin = True
                fields.append("is_soc_admin")
            if fields:
                user.save(update_fields=fields)
            self.stdout.write(self.style.SUCCESS(
                "Configured administrator account is ready."
            ))
            return

        User.objects.create_superuser(
            email=email,
            username=username,
            password=password,
            is_soc_admin=True,
        )
        self.stdout.write(self.style.SUCCESS("Administrator account created."))
