import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from apps.accounts.management.commands.prepare_new_database import (
    ADMIN_ENV_VARS,
    admin_env_is_complete,
    seed_catalog,
)
from apps.catalog.models import Category, Product


class PrepareNewDatabaseTests(TestCase):
    def test_seed_catalog_is_idempotent(self):
        self.assertTrue(seed_catalog())
        self.assertEqual(Category.objects.count(), 2)
        self.assertEqual(Product.objects.count(), 12)

        self.assertFalse(seed_catalog())
        self.assertEqual(Category.objects.count(), 2)
        self.assertEqual(Product.objects.count(), 12)

    def test_admin_env_validation(self):
        empty = {name: "" for name in ADMIN_ENV_VARS}
        with patch.dict(os.environ, empty, clear=False):
            self.assertEqual(admin_env_is_complete()[1], "none")

        partial = dict(empty)
        partial[ADMIN_ENV_VARS[0]] = "ops@bagelbar.test"
        with patch.dict(os.environ, partial, clear=False):
            self.assertEqual(admin_env_is_complete()[1], "partial")

        complete = dict(partial)
        complete[ADMIN_ENV_VARS[1]] = "ops"
        complete[ADMIN_ENV_VARS[2]] = "test-only-password"
        with patch.dict(os.environ, complete, clear=False):
            self.assertTrue(admin_env_is_complete()[0])
            call_command("ensure_admin", verbosity=0)

        user = get_user_model().objects.get(email="ops@bagelbar.test")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_soc_admin)
