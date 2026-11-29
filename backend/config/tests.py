from django.test import RequestFactory, SimpleTestCase
from django.views.generic import TemplateView

from .settings.db import database_config_from_url
from .urls import storefront


class SupabaseDatabaseConfigTests(SimpleTestCase):
    def test_pooled_url_is_serverless_safe(self):
        config = database_config_from_url(
            "postgres://user:placeholder@localhost:6543/postgres",
            conn_max_age=0,
        )
        self.assertTrue(config["ENGINE"].endswith("postgresql"))
        self.assertEqual(config["CONN_MAX_AGE"], 0)
        self.assertTrue(config["CONN_HEALTH_CHECKS"])
        self.assertTrue(config["DISABLE_SERVER_SIDE_CURSORS"])
        self.assertEqual(config["OPTIONS"]["sslmode"], "require")

    def test_sqlite_url_is_not_given_postgres_options(self):
        config = database_config_from_url("sqlite:///:memory:")
        self.assertTrue(config["ENGINE"].endswith("sqlite3"))
        self.assertNotIn("sslmode", config.get("OPTIONS", {}))
        self.assertNotIn("DISABLE_SERVER_SIDE_CURSORS", config)


class PublicRoutesTests(SimpleTestCase):
    def test_storefront_serves_unchanged_html_with_privacy_link(self):
        response = storefront(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/html"))
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("<!DOCTYPE html>", body)
        self.assertIn('href="/privacy/"', body)
        self.assertIn('name="bagelbar-api-base"', body)

    def test_privacy_page_is_available_without_login(self):
        view = TemplateView.as_view(template_name="privacy.html")
        response = view(RequestFactory().get("/privacy/"))
        response.render()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Məxfilik bildirişi", response.content.decode("utf-8"))
