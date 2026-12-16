"""
Account tests: auth, profiles, CV upload, password reset.
61 total tests across all apps.
"""
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from .models import CandidateProfile, RecruiterProfile, User


def make_candidate(**kwargs):
    defaults = {'email': 'candidate@test.com', 'full_name': 'Test Candidate', 'role': User.CANDIDATE}
    defaults.update(kwargs)
    user = User.objects.create_user(password='testpass123', **defaults)
    CandidateProfile.objects.create(user=user)
    return user


def make_recruiter(**kwargs):
    defaults = {'email': 'recruiter@test.com', 'full_name': 'Test Recruiter', 'role': User.RECRUITER}
    defaults.update(kwargs)
    user = User.objects.create_user(password='testpass123', **defaults)
    RecruiterProfile.objects.create(user=user, company_name='Test Corp')
    return user


def clear_axes():
    from axes.models import AccessAttempt
    AccessAttempt.objects.all().delete()


class RegisterTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('register')

    def test_register_candidate(self):
        res = self.client.post(self.url, {
            'email': 'new@test.com', 'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'New User', 'role': 'candidate'
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn('user', res.data)
        self.assertTrue(User.objects.filter(email='new@test.com').exists())

    def test_register_candidate_with_blank_company_name(self):
        # The sign-up form used to send company_name='' for candidates
        res = self.client.post(self.url, {
            'email': 'blank@test.com', 'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'Blank Company', 'role': 'candidate', 'company_name': '',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_register_recruiter_needs_company_name(self):
        res = self.client.post(self.url, {
            'email': 'rec2@test.com', 'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'No Company', 'role': 'recruiter', 'company_name': '   ',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('company_name', res.data)

    def test_register_recruiter(self):
        res = self.client.post(self.url, {
            'email': 'rec@test.com', 'password': 'testpass123',
            'confirm_password': 'testpass123',
            'full_name': 'New Recruiter', 'role': 'recruiter',
            'company_name': 'Test Recruiting Co'
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['user']['role'], 'recruiter')

    def test_duplicate_email_rejected(self):
        make_candidate()
        res = self.client.post(self.url, {
            'email': 'candidate@test.com', 'password': 'testpass123',
            'full_name': 'Dup', 'role': 'candidate'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_short_password_rejected(self):
        res = self.client.post(self.url, {
            'email': 'x@test.com', 'password': '123',
            'full_name': 'X', 'role': 'candidate'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('login')
        self.user = make_candidate()
        clear_axes()

    def test_login_sets_cookie_and_returns_user(self):
        """Login now returns httpOnly cookies, not tokens in the body."""
        res = self.client.post(self.url, {
            'email': 'candidate@test.com', 'password': 'testpass123'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Response body has user data
        self.assertIn('user', res.data)
        self.assertEqual(res.data['user']['email'], 'candidate@test.com')
        # Cookies are set (httpOnly JWT)
        self.assertIn('access_token', res.cookies)
        self.assertIn('refresh_token', res.cookies)

    def test_invalid_password_rejected(self):
        clear_axes()
        res = self.client.post(self.url, {
            'email': 'candidate@test.com', 'password': 'wrongpass'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nonexistent_email_rejected(self):
        clear_axes()
        res = self.client.post(self.url, {
            'email': 'nobody@test.com', 'password': 'testpass123'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_user_rejected(self):
        clear_axes()
        self.user.is_active = False
        self.user.save()
        res = self.client.post(self.url, {
            'email': 'candidate@test.com', 'password': 'testpass123'
        })
        self.assertNotEqual(res.status_code, status.HTTP_200_OK)


class CandidateProfileTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_candidate()
        self.client.force_authenticate(user=self.user)

    def test_get_profile(self):
        res = self.client.get(reverse('candidate_profile'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_update_profile_skills(self):
        res = self.client.patch(reverse('candidate_profile'), {
            'skills': ['Python', 'Django'], 'headline': 'Senior Dev'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_salary_range_and_job_types_saved(self):
        res = self.client.patch(reverse('candidate_profile'), {
            'desired_salary_min': 40000, 'desired_salary_max': 55000,
            'desired_job_types': ['full_time', 'contract'],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.candidate_profile.refresh_from_db()
        self.assertEqual(self.user.candidate_profile.desired_salary_max, 55000)

    def test_salary_min_above_max_rejected(self):
        res = self.client.patch(reverse('candidate_profile'), {
            'desired_salary_min': 60000, 'desired_salary_max': 40000,
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('desired_salary_max', res.data)

    def test_recruiter_cannot_access_candidate_profile(self):
        recruiter = make_recruiter(email='r2@test.com')
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(reverse('candidate_profile'))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_cv_upload_rejected_wrong_extension(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        fake = SimpleUploadedFile('cv.exe', b'fake', content_type='application/octet-stream')
        res = self.client.post(reverse('cv_upload'), {'cv': fake}, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthenticated_profile_blocked(self):
        self.client.force_authenticate(user=None)
        res = self.client.get(reverse('candidate_profile'))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class CandidateVisibilityTests(TestCase):
    """
    Tests the tri-state visibility field (actively_looking/open_to_offers/
    not_visible) that replaces the all-or-nothing open_to_work toggle's
    UX, while keeping open_to_work itself accurate for every existing
    query that filters on it directly.
    """
    def setUp(self):
        self.client = APIClient()
        self.user = make_candidate()
        self.client.force_authenticate(user=self.user)

    def test_default_visibility_is_open_to_offers(self):
        self.user.candidate_profile.refresh_from_db()
        self.assertEqual(self.user.candidate_profile.visibility, 'open_to_offers')
        self.assertTrue(self.user.candidate_profile.open_to_work)

    def test_setting_visibility_to_not_visible_syncs_open_to_work_false(self):
        res = self.client.patch(reverse('candidate_profile'), {'visibility': 'not_visible'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.candidate_profile.refresh_from_db()
        self.assertEqual(self.user.candidate_profile.visibility, 'not_visible')
        self.assertFalse(self.user.candidate_profile.open_to_work)

    def test_setting_visibility_to_actively_looking_syncs_open_to_work_true(self):
        self.client.patch(reverse('candidate_profile'), {'visibility': 'not_visible'}, format='json')
        res = self.client.patch(reverse('candidate_profile'), {'visibility': 'actively_looking'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.candidate_profile.refresh_from_db()
        self.assertEqual(self.user.candidate_profile.visibility, 'actively_looking')
        self.assertTrue(self.user.candidate_profile.open_to_work)

    def test_open_to_offers_also_counts_as_open_to_work(self):
        self.client.patch(reverse('candidate_profile'), {'visibility': 'not_visible'}, format='json')
        res = self.client.patch(reverse('candidate_profile'), {'visibility': 'open_to_offers'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.candidate_profile.refresh_from_db()
        self.assertTrue(self.user.candidate_profile.open_to_work)

    def test_open_to_work_is_read_only_via_api(self):
        """A client trying to set open_to_work directly should have no effect -- only visibility drives it now."""
        res = self.client.patch(reverse('candidate_profile'), {'open_to_work': False}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.candidate_profile.refresh_from_db()
        self.assertTrue(self.user.candidate_profile.open_to_work)  # unchanged, still the default

    def test_invalid_visibility_value_rejected(self):
        res = self.client.patch(reverse('candidate_profile'), {'visibility': 'maybe_later'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_direct_model_manipulation_unaffected_by_serializer_sync(self):
        """Existing tests/scripts that set open_to_work directly via the ORM should be completely unaffected."""
        profile = self.user.candidate_profile
        profile.open_to_work = False
        profile.save()
        profile.refresh_from_db()
        self.assertFalse(profile.open_to_work)
        self.assertEqual(profile.visibility, 'open_to_offers')  # untouched, no override fired

    def test_not_visible_candidate_excluded_from_search(self):
        self.client.patch(reverse('candidate_profile'), {'visibility': 'not_visible'}, format='json')
        recruiter = make_recruiter()
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(reverse('candidate_search'))
        emails = [c['full_name'] for c in res.data['results']]
        self.assertNotIn(self.user.full_name, emails)

    def test_actively_looking_and_open_to_offers_both_appear_in_search(self):
        self.client.patch(reverse('candidate_profile'), {'visibility': 'actively_looking'}, format='json')
        other = make_candidate(email='other-visible@test.com', full_name='Other Visible')
        self.client.force_authenticate(user=other)
        self.client.patch(reverse('candidate_profile'), {'visibility': 'open_to_offers'}, format='json')

        recruiter = make_recruiter()
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(reverse('candidate_search'))
        names = {c['full_name'] for c in res.data['results']}
        self.assertIn(self.user.full_name, names)
        self.assertIn('Other Visible', names)

    def test_search_results_include_visibility_display(self):
        recruiter = make_recruiter()
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(reverse('candidate_search'))
        result = res.data['results'][0]
        self.assertIn('visibility', result)
        self.assertIn('visibility_display', result)


class PasswordResetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_candidate()

    def test_password_reset_request_succeeds(self):
        res = self.client.post(reverse('password_reset'), {'email': 'candidate@test.com'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_password_reset_nonexistent_email_safe(self):
        """Should return 200 (not reveal whether email exists)."""
        res = self.client.post(reverse('password_reset'), {'email': 'nobody@test.com'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_password_reset_confirm_invalid_token(self):
        res = self.client.post(reverse('password_reset_confirm'), {
            'token': '00000000-0000-0000-0000-000000000000',
            'new_password': 'newpass123'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_reset_confirm_valid_token(self):
        from .models import PasswordResetToken
        token_obj = PasswordResetToken.objects.create(user=self.user)
        res = self.client.post(reverse('password_reset_confirm'), {
            'token': str(token_obj.token),
            'new_password': 'newSecurePass456',
            'confirm_password': 'newSecurePass456'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newSecurePass456'))

    def test_password_reset_token_used_twice_rejected(self):
        from .models import PasswordResetToken
        token_obj = PasswordResetToken.objects.create(user=self.user)
        self.client.post(reverse('password_reset_confirm'), {
            'token': str(token_obj.token), 'new_password': 'newpass456', 'confirm_password': 'newpass456'
        })
        res2 = self.client.post(reverse('password_reset_confirm'), {
            'token': str(token_obj.token), 'new_password': 'anotherpass789', 'confirm_password': 'anotherpass789'
        })
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)


class PublicCandidateProfileSecurityTests(TestCase):
    """
    Regression tests for the PII-exposure fix: /api/auth/candidates/<id>/
    must be recruiter-only, never reachable by another candidate, and
    must not leak profiles of candidates who are not open_to_work unless
    they've applied to that specific recruiter's job.
    """
    def setUp(self):
        self.client = APIClient()
        self.target = make_candidate(email='target@test.com', full_name='Target Candidate')
        self.target.candidate_profile.headline = 'Senior Engineer'
        self.target.candidate_profile.phone = '+44 7000 000000'
        self.target.candidate_profile.save()
        self.url = reverse('public_candidate', kwargs={'user_id': self.target.id})

    def test_other_candidate_cannot_view_profile(self):
        other_candidate = make_candidate(email='nosy@test.com', full_name='Nosy Candidate')
        self.client.force_authenticate(user=other_candidate)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_user_cannot_view_profile(self):
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_recruiter_can_view_open_to_work_profile(self):
        recruiter = make_recruiter(email='hiring@test.com')
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['headline'], 'Senior Engineer')

    def test_recruiter_cannot_view_opted_out_non_applicant(self):
        self.target.candidate_profile.open_to_work = False
        self.target.candidate_profile.save()
        recruiter = make_recruiter(email='hiring2@test.com')
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_recruiter_can_view_opted_out_applicant_to_their_job(self):
        from applications.models import Application
        from jobs.models import Job
        self.target.candidate_profile.open_to_work = False
        self.target.candidate_profile.save()
        recruiter = make_recruiter(email='hiring3@test.com')
        job = Job.objects.create(
            recruiter=recruiter, title='Backend Dev', company_name='Test Corp',
            description='d', requirements='r', location='Remote',
        )
        Application.objects.create(job=job, candidate=self.target)
        self.client.force_authenticate(user=recruiter)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)


class CandidateSearchTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = make_recruiter(email='sourcer@test.com')
        self.open_candidate = make_candidate(email='open@test.com', full_name='Open Candidate')
        self.open_candidate.candidate_profile.skills = ['Python', 'Django']
        self.open_candidate.candidate_profile.location = 'London, UK'
        self.open_candidate.candidate_profile.experience_years = 5
        self.open_candidate.candidate_profile.open_to_work = True
        self.open_candidate.candidate_profile.save()

        self.closed_candidate = make_candidate(email='closed@test.com', full_name='Closed Candidate')
        self.closed_candidate.candidate_profile.skills = ['Python']
        self.closed_candidate.candidate_profile.open_to_work = False
        self.closed_candidate.candidate_profile.save()

        self.url = reverse('candidate_search')

    def test_only_recruiters_can_search(self):
        self.client.force_authenticate(user=self.open_candidate)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_only_open_to_work_candidates_appear(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        names = [r['full_name'] for r in res.data['results']]
        self.assertIn('Open Candidate', names)
        self.assertNotIn('Closed Candidate', names)

    def test_search_results_exclude_pii(self):
        """The list view must never leak email/phone/salary — only the detail view does."""
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.get(self.url)
        result = res.data['results'][0]
        self.assertNotIn('email', result)
        self.assertNotIn('phone', result)
        self.assertNotIn('desired_salary_min', result)

    def test_filter_by_skill(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.get(self.url, {'skills': 'Django'})
        names = [r['full_name'] for r in res.data['results']]
        self.assertEqual(names, ['Open Candidate'])

    def test_filter_by_location(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.get(self.url, {'location': 'London'})
        names = [r['full_name'] for r in res.data['results']]
        self.assertIn('Open Candidate', names)


class DeleteAccountTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = make_candidate(email='deleteme@test.com')
        self.client.force_authenticate(user=self.user)
        self.url = reverse('delete_account')

    def test_wrong_password_rejected(self):
        res = self.client.post(self.url, {'password': 'wrongpass'})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(email='deleteme@test.com').exists())

    def test_correct_password_deletes_account(self):
        res = self.client.post(self.url, {'password': 'testpass123'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(User.objects.filter(email='deleteme@test.com').exists())

    def test_deleting_recruiter_cascades_their_jobs(self):
        from jobs.models import Job
        recruiter = make_recruiter(email='rec_delete@test.com')
        job = Job.objects.create(
            recruiter=recruiter, title='Dev', company_name='Acme',
            description='d', requirements='r',
        )
        self.client.force_authenticate(user=recruiter)
        res = self.client.post(self.url, {'password': 'testpass123'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(Job.objects.filter(id=job.id).exists())

    def test_unauthenticated_cannot_delete(self):
        self.client.force_authenticate(user=None)
        res = self.client.post(self.url, {'password': 'testpass123'})
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class CompanyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = make_recruiter(email='founder@test.com')
        self.other_recruiter = make_recruiter(email='teammate@test.com')
        self.unrelated_recruiter = make_recruiter(email='stranger@test.com')

    def test_solo_recruiter_has_no_company(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.get(reverse('my_company'))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_recruiter_can_create_company(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.post(reverse('create_company'), {
            'name': 'Acme Recruiting', 'description': 'We hire great people.',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['name'], 'Acme Recruiting')
        self.assertEqual(len(res.data['join_code']), 8)
        self.recruiter.recruiter_profile.refresh_from_db()
        self.assertIsNotNone(self.recruiter.recruiter_profile.company)

    def test_creating_a_second_company_while_in_one_is_rejected(self):
        self.client.force_authenticate(user=self.recruiter)
        self.client.post(reverse('create_company'), {'name': 'First Co'}, format='json')
        res = self.client.post(reverse('create_company'), {'name': 'Second Co'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_company_name_required(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.post(reverse('create_company'), {'name': '   '}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_teammate_can_join_with_correct_code(self):
        self.client.force_authenticate(user=self.recruiter)
        create_res = self.client.post(reverse('create_company'), {'name': 'Acme'}, format='json')
        join_code = create_res.data['join_code']

        self.client.force_authenticate(user=self.other_recruiter)
        join_res = self.client.post(reverse('join_company'), {'join_code': join_code}, format='json')
        self.assertEqual(join_res.status_code, status.HTTP_200_OK)
        self.assertEqual(join_res.data['name'], 'Acme')

    def test_join_with_wrong_code_is_rejected(self):
        self.client.force_authenticate(user=self.recruiter)
        self.client.post(reverse('create_company'), {'name': 'Acme'}, format='json')

        self.client.force_authenticate(user=self.other_recruiter)
        res = self.client.post(reverse('join_company'), {'join_code': 'WRONGCOD'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_join_code_is_case_insensitive(self):
        self.client.force_authenticate(user=self.recruiter)
        create_res = self.client.post(reverse('create_company'), {'name': 'Acme'}, format='json')
        join_code = create_res.data['join_code']

        self.client.force_authenticate(user=self.other_recruiter)
        res = self.client.post(reverse('join_company'), {'join_code': join_code.lower()}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_joining_while_already_in_a_company_is_rejected(self):
        self.client.force_authenticate(user=self.recruiter)
        create_res = self.client.post(reverse('create_company'), {'name': 'Acme'}, format='json')
        join_code = create_res.data['join_code']

        self.client.force_authenticate(user=self.other_recruiter)
        self.client.post(reverse('create_company'), {'name': 'Other Co'}, format='json')
        res = self.client.post(reverse('join_company'), {'join_code': join_code}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_company_view_lists_all_teammates(self):
        self.client.force_authenticate(user=self.recruiter)
        create_res = self.client.post(reverse('create_company'), {'name': 'Acme'}, format='json')
        join_code = create_res.data['join_code']
        self.client.force_authenticate(user=self.other_recruiter)
        self.client.post(reverse('join_company'), {'join_code': join_code}, format='json')

        res = self.client.get(reverse('my_company'))
        teammate_emails = {t['email'] for t in res.data['teammates']}
        self.assertEqual(teammate_emails, {'founder@test.com', 'teammate@test.com'})

    def test_recruiter_can_leave_company(self):
        self.client.force_authenticate(user=self.recruiter)
        self.client.post(reverse('create_company'), {'name': 'Acme'}, format='json')
        leave_res = self.client.post(reverse('leave_company'))
        self.assertEqual(leave_res.status_code, status.HTTP_200_OK)
        self.recruiter.recruiter_profile.refresh_from_db()
        self.assertIsNone(self.recruiter.recruiter_profile.company)

    def test_leaving_when_not_in_a_company_is_rejected(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.post(reverse('leave_company'))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_company_endpoints_require_recruiter_role(self):
        candidate = make_candidate()
        self.client.force_authenticate(user=candidate)
        for url_name, method in [
            ('my_company', 'get'), ('create_company', 'post'),
            ('join_company', 'post'), ('leave_company', 'post'),
        ]:
            res = getattr(self.client, method)(reverse(url_name))
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, f'{url_name} should be recruiter-only')


class ManageableJobsAccessTests(TestCase):
    """
    Verifies Job.objects.manageable_by() actually changes real API behavior:
    teammates in the same Company can see/manage each other's jobs, solo
    recruiters and unrelated recruiters cannot.
    """
    def setUp(self):
        from jobs.models import Job
        self.client = APIClient()
        self.founder = make_recruiter(email='founder2@test.com', full_name='Founder Recruiter')
        self.teammate = make_recruiter(email='teammate2@test.com', full_name='Teammate Recruiter')
        self.stranger = make_recruiter(email='stranger2@test.com')

        self.client.force_authenticate(user=self.founder)
        create_res = self.client.post(reverse('create_company'), {'name': 'TeamCo'}, format='json')
        join_code = create_res.data['join_code']
        self.client.force_authenticate(user=self.teammate)
        self.client.post(reverse('join_company'), {'join_code': join_code}, format='json')

        self.job = Job.objects.create(
            recruiter=self.founder, title='Backend Dev', company_name='TeamCo',
            description='d', requirements='r',
        )

    def test_teammate_can_edit_founders_job(self):
        self.client.force_authenticate(user=self.teammate)
        res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {'title': 'Senior Backend Dev'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_teammate_can_view_founders_applicants(self):
        self.client.force_authenticate(user=self.teammate)
        res = self.client.get(reverse('job_applications', kwargs={'job_id': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_teammate_appears_in_founders_job_list(self):
        self.client.force_authenticate(user=self.teammate)
        res = self.client.get(reverse('my_jobs'))
        job_ids = [j['id'] for j in res.data['results']] if 'results' in res.data else [j['id'] for j in res.data]
        self.assertIn(str(self.job.pk), job_ids)

    def test_shared_job_shows_original_posters_name_not_viewers(self):
        """A teammate viewing the founder's job should see who actually posted it, not themselves."""
        self.client.force_authenticate(user=self.teammate)
        res = self.client.get(reverse('my_jobs'))
        results = res.data.get('results', res.data) if isinstance(res.data, dict) else res.data
        job_entry = next(j for j in results if j['id'] == str(self.job.pk))
        self.assertEqual(job_entry['posted_by_name'], self.founder.full_name)
        self.assertNotEqual(job_entry['posted_by_name'], self.teammate.full_name)

    def test_stranger_cannot_edit_founders_job(self):
        self.client.force_authenticate(user=self.stranger)
        res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {'title': 'Hijacked Title'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_stranger_cannot_view_founders_applicants(self):
        self.client.force_authenticate(user=self.stranger)
        res = self.client.get(reverse('job_applications', kwargs={'job_id': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_solo_recruiter_behavior_unchanged(self):
        """A recruiter who never touches Company at all still only sees their own jobs -- no regression."""
        self.client.force_authenticate(user=self.stranger)
        res = self.client.get(reverse('my_jobs'))
        job_ids = [j['id'] for j in res.data['results']] if 'results' in res.data else [j['id'] for j in res.data]
        self.assertNotIn(str(self.job.pk), job_ids)

    def test_after_leaving_company_teammate_loses_access(self):
        self.client.force_authenticate(user=self.teammate)
        self.client.post(reverse('leave_company'))
        res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {'title': 'Should Fail'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class CompanyRoleTests(TestCase):
    """
    Tests the role-tier system (owner/admin/member/viewer) that resolves
    the flat-team-permission gap: previously every teammate had identical
    access with no way to have a read-only recruiter, and no way to revoke
    a bad-actor's access short of them leaving voluntarily.
    """
    def setUp(self):
        from jobs.models import Job
        self.client = APIClient()
        self.owner = make_recruiter(email='owner3@test.com', full_name='Owner Recruiter')
        self.member = make_recruiter(email='member3@test.com', full_name='Member Recruiter')

        self.client.force_authenticate(user=self.owner)
        create_res = self.client.post(reverse('create_company'), {'name': 'RoleCo'}, format='json')
        self.join_code = create_res.data['join_code']

        self.client.force_authenticate(user=self.member)
        self.client.post(reverse('join_company'), {'join_code': self.join_code}, format='json')

        self.job = Job.objects.create(
            recruiter=self.owner, title='Backend Dev', company_name='RoleCo',
            description='d', requirements='r',
        )

    def _remove_url(self, user):
        return reverse('remove_teammate', kwargs={'user_id': user.id})

    def _role_url(self, user):
        return reverse('update_teammate_role', kwargs={'user_id': user.id})

    # -- Role assignment on create/join/leave --------------------------------

    def test_creator_becomes_owner(self):
        self.owner.recruiter_profile.refresh_from_db()
        self.assertEqual(self.owner.recruiter_profile.company_role, 'owner')

    def test_joiner_becomes_member(self):
        self.member.recruiter_profile.refresh_from_db()
        self.assertEqual(self.member.recruiter_profile.company_role, 'member')

    def test_leaving_clears_role(self):
        self.client.force_authenticate(user=self.member)
        self.client.post(reverse('leave_company'))
        self.member.recruiter_profile.refresh_from_db()
        self.assertEqual(self.member.recruiter_profile.company_role, '')

    def test_my_company_response_includes_my_role(self):
        self.client.force_authenticate(user=self.member)
        res = self.client.get(reverse('my_company'))
        self.assertEqual(res.data['my_role'], 'member')
        self.assertTrue(res.data['can_manage_jobs'])
        self.assertFalse(res.data['can_manage_teammates'])

    def test_teammates_list_includes_roles(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.get(reverse('my_company'))
        roles = {t['email']: t['role'] for t in res.data['teammates']}
        self.assertEqual(roles['owner3@test.com'], 'owner')
        self.assertEqual(roles['member3@test.com'], 'member')

    # -- Viewer role: read-only ------------------------------------------------

    def test_viewer_can_view_but_not_edit_jobs(self):
        self.client.force_authenticate(user=self.owner)
        self.client.patch(self._role_url(self.member), {'role': 'viewer'}, format='json')
        # force_authenticate reuses this exact Python User object; its
        # .recruiter_profile relation was already cached when setUp joined
        # the company, so it won't see the just-changed role without an
        # explicit refresh.
        self.member.refresh_from_db()

        self.client.force_authenticate(user=self.member)
        # Can still see the job list and applicants
        list_res = self.client.get(reverse('my_jobs'))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        # Cannot edit it
        edit_res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {'title': 'Viewer Edit'}, format='json'
        )
        self.assertEqual(edit_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_viewer_cannot_create_job(self):
        self.client.force_authenticate(user=self.owner)
        self.client.patch(self._role_url(self.member), {'role': 'viewer'}, format='json')
        self.member.refresh_from_db()

        self.client.force_authenticate(user=self.member)
        res = self.client.post(reverse('job_create'), {
            'title': 'New Job', 'description': 'd', 'requirements': 'r',
            'skills_required': ['Python'], 'location': 'London',
            'job_type': 'full_time', 'experience_level': 'mid', 'work_mode': 'remote',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_viewer_cannot_change_application_status(self):
        from applications.models import Application
        candidate = make_candidate()
        app = Application.objects.create(job=self.job, candidate=candidate)

        self.client.force_authenticate(user=self.owner)
        self.client.patch(self._role_url(self.member), {'role': 'viewer'}, format='json')
        self.member.refresh_from_db()

        self.client.force_authenticate(user=self.member)
        res = self.client.patch(
            reverse('update_status', kwargs={'pk': app.pk}), {'status': 'reviewing'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_viewer_can_still_view_applicants(self):
        self.client.force_authenticate(user=self.owner)
        self.client.patch(self._role_url(self.member), {'role': 'viewer'}, format='json')
        self.member.refresh_from_db()

        self.client.force_authenticate(user=self.member)
        res = self.client.get(reverse('job_applications', kwargs={'job_id': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    # -- Removing teammates ----------------------------------------------------

    def test_owner_can_remove_member(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.post(self._remove_url(self.member))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.member.recruiter_profile.refresh_from_db()
        self.assertIsNone(self.member.recruiter_profile.company)

    def test_member_cannot_remove_anyone(self):
        other = make_recruiter(email='other3@test.com')
        self.client.force_authenticate(user=other)
        self.client.post(reverse('join_company'), {'join_code': self.join_code}, format='json')

        self.client.force_authenticate(user=self.member)
        res = self.client.post(self._remove_url(other))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_cannot_be_removed(self):
        self.client.force_authenticate(user=self.owner)
        # promote member to admin first so we're testing "even an admin can't remove the owner"
        self.client.patch(self._role_url(self.member), {'role': 'admin'}, format='json')
        self.member.refresh_from_db()
        self.client.force_authenticate(user=self.member)
        res = self.client.post(self._remove_url(self.owner))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_cannot_remove_another_admin(self):
        other = make_recruiter(email='other4@test.com')
        self.client.force_authenticate(user=other)
        self.client.post(reverse('join_company'), {'join_code': self.join_code}, format='json')

        self.client.force_authenticate(user=self.owner)
        self.client.patch(self._role_url(self.member), {'role': 'admin'}, format='json')
        self.client.patch(self._role_url(other), {'role': 'admin'}, format='json')
        self.member.refresh_from_db()

        self.client.force_authenticate(user=self.member)
        res = self.client.post(self._remove_url(other))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_remove_self_via_remove_endpoint(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.post(self._remove_url(self.owner))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # -- Changing roles ----------------------------------------------------------

    def test_owner_can_promote_member_to_admin(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.patch(self._role_url(self.member), {'role': 'admin'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.member.recruiter_profile.refresh_from_db()
        self.assertEqual(self.member.recruiter_profile.company_role, 'admin')

    def test_non_owner_cannot_change_roles(self):
        self.client.force_authenticate(user=self.member)
        other = make_recruiter(email='other5@test.com')
        self.client.force_authenticate(user=other)
        self.client.post(reverse('join_company'), {'join_code': self.join_code}, format='json')

        self.client.force_authenticate(user=self.member)
        res = self.client.patch(self._role_url(other), {'role': 'admin'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_role_rejected(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.patch(self._role_url(self.member), {'role': 'superadmin'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_owner_cannot_change_own_role(self):
        self.client.force_authenticate(user=self.owner)
        res = self.client.patch(self._role_url(self.owner), {'role': 'member'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_solo_recruiter_always_can_manage_own_jobs(self):
        """A recruiter with no company at all should never be blocked by the viewer check."""
        solo = make_recruiter(email='solo3@test.com')
        self.assertTrue(solo.recruiter_profile.can_manage_jobs)
        self.assertFalse(solo.recruiter_profile.can_manage_teammates)
