from django.test import RequestFactory, TestCase, override_settings

from .middleware import get_real_ip


class GetRealIpTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def request_with(self, **meta):
        request = self.factory.get("/healthz")
        for key, value in meta.items():
            request.META[key] = value
        return request

    @override_settings(TRUST_VERCEL_PROXY=False, TRUST_CLOUDFLARE=False)
    def test_proxy_headers_ignored_by_default(self):
        request = self.request_with(
            REMOTE_ADDR="203.0.113.10",
            HTTP_CF_CONNECTING_IP="198.51.100.7",
            HTTP_CF_RAY="ray-1",
            HTTP_X_VERCEL_ID="iad1::ray-1",
            HTTP_X_VERCEL_FORWARDED_FOR="192.0.2.9",
        )
        self.assertEqual(str(get_real_ip(request)), "203.0.113.10")

    @override_settings(TRUST_VERCEL_PROXY=True, TRUST_CLOUDFLARE=False)
    def test_vercel_header_used_with_marker(self):
        request = self.request_with(
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_VERCEL_ID="iad1::ray-1",
            HTTP_X_VERCEL_FORWARDED_FOR="192.0.2.9, 10.0.0.1",
            HTTP_X_FORWARDED_FOR="198.51.100.7",
        )
        self.assertEqual(str(get_real_ip(request)), "192.0.2.9")

    @override_settings(TRUST_VERCEL_PROXY=True, TRUST_CLOUDFLARE=False)
    def test_vercel_header_ignored_without_marker(self):
        request = self.request_with(
            REMOTE_ADDR="203.0.113.10",
            HTTP_X_VERCEL_FORWARDED_FOR="192.0.2.9",
        )
        self.assertEqual(str(get_real_ip(request)), "203.0.113.10")

    @override_settings(TRUST_VERCEL_PROXY=True, TRUST_CLOUDFLARE=True)
    def test_cloudflare_header_when_explicitly_enabled(self):
        request = self.request_with(
            REMOTE_ADDR="127.0.0.1",
            HTTP_CF_RAY="ray-1",
            HTTP_CF_CONNECTING_IP="198.51.100.7",
            HTTP_X_VERCEL_ID="iad1::ray-1",
            HTTP_X_VERCEL_FORWARDED_FOR="192.0.2.9",
        )
        self.assertEqual(str(get_real_ip(request)), "198.51.100.7")

    @override_settings(TRUST_VERCEL_PROXY=False, TRUST_CLOUDFLARE=True)
    def test_cloudflare_header_requires_cf_ray(self):
        request = self.request_with(
            REMOTE_ADDR="203.0.113.10",
            HTTP_CF_CONNECTING_IP="198.51.100.7",
        )
        self.assertEqual(str(get_real_ip(request)), "203.0.113.10")
