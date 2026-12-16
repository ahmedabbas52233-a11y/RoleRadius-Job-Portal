"""Regression tests for paths found untested during the final verification pass:
CV upload validation, logout, token refresh, change password, resend verification,
and the matching endpoints."""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from .models import CandidateProfile, RecruiterProfile, User


def _candidate(email='extra.cand@test.com'):
    u = User.objects.create_user(email=email, password='testpass123', full_name='Extra Cand', role=User.CANDIDATE)
    CandidateProfile.objects.create(user=u)
    return u


def _recruiter(email='extra.rec@test.com'):
    u = User.objects.create_user(email=email, password='testpass123', full_name='Extra Rec', role=User.RECRUITER)
    RecruiterProfile.objects.create(user=u, company_name='Extra Corp')
    return u


def _docx_bytes():
    from docx import Document
    d = Document()
    d.add_paragraph('Python Django developer with five years of experience.')
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


class CVUploadValidationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = _candidate()
        self.client.force_authenticate(user=self.user)
        self.url = reverse('cv_upload')

    def _post(self, name, content, ctype='application/octet-stream'):
        return self.client.post(self.url, {'cv': SimpleUploadedFile(name, content, content_type=ctype)}, format='multipart')

    def test_rejects_disallowed_extension(self):
        self.assertEqual(self._post('evil.exe', b'MZ fake').status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_fake_pdf_by_content(self):
        res = self._post('fake.pdf', b'this is not a pdf at all', 'application/pdf')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_missing_file(self):
        self.assertEqual(self.client.post(self.url, {}, format='multipart').status_code, 400)

    def test_rejects_oversize_file(self):
        res = self._post('big.txt', b'a' * (5 * 1024 * 1024 + 1), 'text/plain')
        self.assertEqual(res.status_code, 400)

    def test_accepts_docx_and_indexes_text(self):
        res = self._post('cv.docx', _docx_bytes())
        self.assertEqual(res.status_code, 200, res.data)
        self.user.candidate_profile.refresh_from_db()
        self.assertIn('django', self.user.candidate_profile.cv_text.lower())

    def test_recruiter_cannot_upload_cv(self):
        self.client.force_authenticate(user=_recruiter())
        self.assertEqual(self._post('cv.txt', b'hello', 'text/plain').status_code, 403)


class AuthLifecycleTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = _candidate('life@test.com')
        from django.core.cache import cache
        cache.clear()  # reset DRF throttle counters shared across tests
        from axes.models import AccessAttempt
        AccessAttempt.objects.all().delete()

    def _login(self):
        return self.client.post(reverse('login'), {'email': 'life@test.com', 'password': 'testpass123'})

    def test_refresh_issues_new_access_cookie(self):
        login = self._login()
        self.assertEqual(login.status_code, 200, getattr(login, 'data', None))
        res = self.client.post(reverse('token_refresh'))
        self.assertEqual(res.status_code, 200)
        self.assertIn('access_token', res.cookies)

    def test_refresh_without_cookie_is_rejected(self):
        res = APIClient().post(reverse('token_refresh'))
        self.assertIn(res.status_code, (400, 401))

    def test_logout_clears_cookies(self):
        self._login()
        res = self.client.post(reverse('logout'))
        self.assertIn(res.status_code, (200, 204))
        self.assertEqual(res.cookies['access_token'].value, '')

    def test_change_password_requires_correct_old_password(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(reverse('change_password'), {
            'old_password': 'wrong', 'new_password': 'BrandNewPass123!', 'confirm_password': 'BrandNewPass123!'})
        self.assertEqual(res.status_code, 400)

    def test_change_password_success(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(reverse('change_password'), {
            'old_password': 'testpass123', 'new_password': 'BrandNewPass123!', 'confirm_password': 'BrandNewPass123!'})
        self.assertEqual(res.status_code, 200, res.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('BrandNewPass123!'))

    def test_resend_verification_route_accepts_post(self):
        """Regression: '/verify-email/resend/' must not be captured by the <token> route (was 405)."""
        self.client.force_authenticate(user=self.user)
        res = self.client.post('/api/auth/verify-email/resend/')
        self.assertNotEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(res.status_code, 200, getattr(res, 'data', None))
