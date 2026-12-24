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
from rest_framework_simplejwt.tokens import RefreshToken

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


class RefreshRotationAndLogoutTests(TestCase):
    """Refresh tokens are single-use, and signing out really revokes them."""

    def setUp(self):
        cache.clear()
        from axes.models import AccessAttempt
        AccessAttempt.objects.all().delete()
        self.user = make_candidate('rotate@test.com')
        self.client = APIClient()
        res = self.client.post(reverse('login'), {'email': 'rotate@test.com', 'password': STRONG}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.first_refresh = res.cookies['refresh_token'].value

    def _refresh_with(self, token):
        client = APIClient()
        client.cookies['refresh_token'] = token
        return client.post(reverse('token_refresh'))

    def _is_blacklisted(self, token):
        return BlacklistedToken.objects.filter(token__token=token).exists()

    def test_refresh_issues_a_new_refresh_token_and_blacklists_the_old_one(self):
        res = self.client.post(reverse('token_refresh'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        new_refresh = res.cookies['refresh_token'].value
        self.assertNotEqual(new_refresh, self.first_refresh)
        self.assertIn('access_token', res.cookies)
        self.assertTrue(self._is_blacklisted(self.first_refresh))
        self.assertFalse(self._is_blacklisted(new_refresh))

    def test_a_used_refresh_token_cannot_be_used_again(self):
        self.assertEqual(self._refresh_with(self.first_refresh).status_code, status.HTTP_200_OK)
        self.assertEqual(self._refresh_with(self.first_refresh).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_the_new_refresh_token_keeps_working(self):
        second = self._refresh_with(self.first_refresh).cookies['refresh_token'].value
        third = self._refresh_with(second)
        self.assertEqual(third.status_code, status.HTTP_200_OK)

    def test_deactivated_account_cannot_refresh(self):
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        self.assertEqual(self._refresh_with(self.first_refresh).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_cookie_reaches_refresh_and_logout_but_not_the_rest_of_the_api(self):
        path = self.client.post(reverse('token_refresh')).cookies['refresh_token']['path']
        self.assertTrue(reverse('token_refresh').startswith(path))
        self.assertTrue(reverse('logout').startswith(path))
        self.assertFalse(reverse('job_list').startswith(path))
        self.assertTrue(self.client.post(reverse('token_refresh')).cookies['refresh_token']['httponly'])

    def test_logout_blacklists_the_refresh_token_and_clears_cookies(self):
        res = self.client.post(reverse('logout'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.cookies['access_token'].value, '')
        self.assertEqual(res.cookies['refresh_token'].value, '')
        self.assertTrue(self._is_blacklisted(self.first_refresh))
        self.assertEqual(self._refresh_with(self.first_refresh).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_works_after_the_access_token_has_expired(self):
        client = APIClient()                      # no access token at all
        client.cookies['refresh_token'] = self.first_refresh
        res = client.post(reverse('logout'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(self._is_blacklisted(self.first_refresh))

    def test_logout_without_any_cookie_still_succeeds(self):
        self.assertEqual(APIClient().post(reverse('logout')).status_code, status.HTTP_200_OK)


class CookieCsrfTests(TestCase):
    """Requests authenticated by the cookie need a matching CSRF token to change data."""

    def setUp(self):
        cache.clear()
        from axes.models import AccessAttempt
        AccessAttempt.objects.all().delete()
        self.user = make_candidate('csrf@test.com')
        self.client = APIClient(enforce_csrf_checks=True)
        self.login = self.client.post(reverse('login'), {'email': 'csrf@test.com', 'password': STRONG}, format='json')

    def test_login_issues_a_csrf_cookie(self):
        self.assertEqual(self.login.status_code, status.HTTP_200_OK)
        self.assertTrue(self.login.cookies['csrftoken'].value)
        self.assertFalse(self.login.cookies['csrftoken']['httponly'])   # the app must be able to read it

    def test_a_change_without_the_csrf_header_is_refused(self):
        res = self.client.patch(reverse('me'), {'full_name': 'Changed'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('CSRF', str(res.data))
        self.user.refresh_from_db()
        self.assertEqual(self.user.full_name, 'Cand Idate')

    def test_a_change_with_the_csrf_header_is_allowed(self):
        token = self.client.cookies['csrftoken'].value
        res = self.client.patch(reverse('me'), {'full_name': 'Changed'}, format='json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_reading_needs_no_csrf_header(self):
        self.assertEqual(self.client.get(reverse('me')).status_code, status.HTTP_200_OK)

    def test_loading_the_current_user_issues_a_csrf_cookie(self):
        del self.client.cookies['csrftoken']
        res = self.client.get(reverse('me'))
        self.assertTrue(res.cookies['csrftoken'].value)

    def test_bearer_token_clients_need_no_csrf_token(self):
        access = str(RefreshToken.for_user(self.user).access_token)
        client = APIClient(enforce_csrf_checks=True)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        res = client.patch(reverse('me'), {'full_name': 'Via API'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
