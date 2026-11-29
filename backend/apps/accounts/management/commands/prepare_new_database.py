"""Idempotent preparation of a fresh Supabase PostgreSQL database.

The release settings module automatically switches to the direct, non-pooling
Supabase URL (POSTGRES_URL_NON_POOLING) for schema work:

    python manage.py prepare_new_database --settings=config.settings.release

Nothing here runs automatically on application startup or during the build.
"""
import os

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from apps.catalog.models import Category, Product

ADMIN_ENV_VARS = (
    "DJANGO_SUPERUSER_EMAIL",
    "DJANGO_SUPERUSER_USERNAME",
    "DJANGO_SUPERUSER_PASSWORD",
)


def seed_catalog():
    """Load catalog_initial.json only when the catalog is still empty."""
    if Category.objects.exists() or Product.objects.exists():
        return False
    call_command("loaddata", "catalog_initial", verbosity=0)
    return True


def admin_env_is_complete():
    """Return (is_complete, state) for the deployment admin variables."""
    values = [os.environ.get(name, "").strip() for name in ADMIN_ENV_VARS]
    if not any(values):
        return False, "none"
    if not all(values):
        return False, "partial"
    return True, "complete"


class Command(BaseCommand):
    help = "Migrate, seed the initial catalog, and ensure the deployment admin exists."

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-catalog",
            action="store_true",
            help="Do not load catalog_initial.json.",
        )
        parser.add_argument(
            "--skip-admin",
            action="store_true",
            help="Do not require/create the deployment administrator.",
        )

    def handle(self, *args, **options):
        verbosity = options.get("verbosity", 1)

        self.stdout.write("Applying migrations...")
        call_command("migrate", interactive=False, verbosity=verbosity)

        if not options["skip_catalog"]:
            if seed_catalog():
                self.stdout.write(self.style.SUCCESS("Initial catalog loaded."))
            else:
                self.stdout.write("Catalog already populated; fixture skipped.")

        if not options["skip_admin"]:
            ready, state = admin_env_is_complete()
            if state == "none":
                raise CommandError(
                    "Set DJANGO_SUPERUSER_EMAIL, DJANGO_SUPERUSER_USERNAME and "
                    "DJANGO_SUPERUSER_PASSWORD, or pass --skip-admin."
                )
            if state == "partial":
                raise CommandError(
                    "DJANGO_SUPERUSER_EMAIL, DJANGO_SUPERUSER_USERNAME and "
                    "DJANGO_SUPERUSER_PASSWORD must all be set together."
                )
            call_command("ensure_admin", verbosity=verbosity)
            self.stdout.write(self.style.SUCCESS("Deployment admin is ready."))

        self.stdout.write(self.style.SUCCESS("Database preparation complete."))
