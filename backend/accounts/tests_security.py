"""Regression tests for the December 2026 security review."""
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from accounts.models import CandidateProfile, PasswordResetToken, User

STRONG = 'Harbour-Lantern-42'


def make_candidate(email='cand@test.com', password=STRONG):
    user = User.objects.create_user(email=email, password=password, full_name='Cand Idate', role=User.CANDIDATE)
    CandidateProfile.objects.create(user=user)
    return user


class AccountFieldLockTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = make_candidate()
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_candidate_cannot_become_recruiter(self):
        res = self.client.patch(reverse('me'), {'role': User.RECRUITER}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.CANDIDATE)
        # ...and so still can't reach recruiter-only talent search
        self.assertEqual(self.client.get(reverse('candidate_search')).status_code, status.HTTP_403_FORBIDDEN)

    def test_email_cannot_be_changed_through_me(self):
        self.client.patch(reverse('me'), {'email': 'attacker@test.com'}, format='json')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'cand@test.com')

    def test_name_can_still_be_changed(self):
        self.client.patch(reverse('me'), {'full_name': 'New Name'}, format='json')
        self.user.refresh_from_db()
        self.assertEqual(self.user.full_name, 'New Name')


class PasswordStrengthTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def _register(self, password, email='weak@test.com'):
        return self.client.post(reverse('register'), {
            'email': email, 'full_name': 'Weak Pass', 'role': 'candidate',
            'password': password, 'confirm_password': password,
        }, format='json')

    def test_common_password_rejected(self):
        res = self._register('password')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', res.data)

    def test_all_numeric_password_rejected(self):
        self.assertEqual(self._register('12345678').status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_like_email_rejected(self):
        self.assertEqual(self._register('weakpass@test', email='weakpass@test.com').status_code,
                         status.HTTP_400_BAD_REQUEST)

    def test_strong_password_accepted(self):
        self.assertEqual(self._register(STRONG).status_code, status.HTTP_201_CREATED)

    def test_change_password_rejects_weak(self):
        user = make_candidate()
        self.client.force_authenticate(user=user)
        res = self.client.post(reverse('change_password'), {
            'old_password': STRONG, 'new_password': 'password', 'confirm_password': 'password',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_rejects_weak(self):
        user = make_candidate()
        token = PasswordResetToken.objects.create(user=user)
        res = self.client.post(reverse('password_reset_confirm'), {
            'token': str(token.token), 'new_password': '12345678', 'confirm_password': '12345678',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertTrue(user.check_password(STRONG))


class SessionRevocationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = make_candidate()
        self.client = APIClient()

    def _login(self):
        res = APIClient().post(reverse('login'), {'email': self.user.email, 'password': STRONG}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_reset_signs_out_everywhere_and_kills_other_links(self):
        self._login()
        self._login()
        first = PasswordResetToken.objects.create(user=self.user)
        second = PasswordResetToken.objects.create(user=self.user)
        res = self.client.post(reverse('password_reset_confirm'), {
            'token': str(first.token), 'new_password': 'Copper-Kettle-77', 'confirm_password': 'Copper-Kettle-77',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        outstanding = OutstandingToken.objects.filter(user=self.user).count()
        self.assertEqual(BlacklistedToken.objects.filter(token__user=self.user).count(), outstanding)
        second.refresh_from_db()
        self.assertTrue(second.used)

    def test_change_password_keeps_current_session_only(self):
        self._login()   # another device
        self.client.force_authenticate(user=self.user)
        res = self.client.post(reverse('change_password'), {
            'old_password': STRONG, 'new_password': 'Copper-Kettle-77', 'confirm_password': 'Copper-Kettle-77',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('refresh_token', res.cookies)
        new_refresh = res.cookies['refresh_token'].value
        blacklisted = set(BlacklistedToken.objects.values_list('token__token', flat=True))
        self.assertNotIn(new_refresh, blacklisted)
        self.assertEqual(len(blacklisted), OutstandingToken.objects.filter(user=self.user).count() - 1)
