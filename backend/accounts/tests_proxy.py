"""Account lockout and client-IP handling behind (or without) a proxy."""
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.middleware import SecurityAuditMiddleware
from accounts.models import CandidateProfile, User

PASSWORD = 'Harbour-Lantern-42'


class LockoutTests(TestCase):
    def setUp(self):
        from axes.models import AccessAttempt
        AccessAttempt.objects.all().delete()
        cache.clear()
        for email in ('victim@test.com', 'other@test.com'):
            user = User.objects.create_user(email=email, password=PASSWORD, full_name='X', role=User.CANDIDATE)
            CandidateProfile.objects.create(user=user)

    def _login(self, email, password):
        return APIClient().post(reverse('login'), {'email': email, 'password': password}, format='json')

    def test_failures_lock_that_account_not_everyone_on_the_ip(self):
        for _ in range(5):
            self._login('victim@test.com', 'wrong-password')
        cache.clear()   # reset the per-IP login throttle; the axes lockout lives in the database
        self.assertEqual(self._login('victim@test.com', PASSWORD).status_code, 429)
        # Someone else on the same IP (all tests share 127.0.0.1) can still sign in
        self.assertEqual(self._login('other@test.com', PASSWORD).status_code, 200)


class ClientIpTests(TestCase):
    def _ip(self, xff):
        request = RequestFactory().get('/', HTTP_X_FORWARDED_FOR=xff, REMOTE_ADDR='10.0.0.2')
        return SecurityAuditMiddleware._get_ip(request)

    @override_settings(NUM_PROXIES=0)
    def test_forwarded_header_ignored_without_proxy(self):
        self.assertEqual(self._ip('6.6.6.6'), '10.0.0.2')

    @override_settings(NUM_PROXIES=1)
    def test_proxy_appended_address_used_not_forged_one(self):
        # The client forged 6.6.6.6; nginx appended the real address 203.0.113.9
        self.assertEqual(self._ip('6.6.6.6, 203.0.113.9'), '203.0.113.9')
