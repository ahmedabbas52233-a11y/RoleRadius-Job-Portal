"""CV upload safety and teammate access to applicants."""
import shutil
import tempfile
from unittest import mock

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import CandidateProfile, Company, RecruiterProfile, User
from applications.models import Application
from jobs.models import Job

MEDIA = tempfile.mkdtemp()
PASSWORD = 'Harbour-Lantern-42'


@override_settings(MEDIA_ROOT=MEDIA, STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})
class CVUploadTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email='cv@t.com', password=PASSWORD, full_name='CV', role=User.CANDIDATE)
        self.profile = CandidateProfile.objects.create(user=self.user)
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _upload(self, name, content=b'Python developer with Django and SQL experience.'):
        return self.client.post(reverse('cv_upload'), {'cv': SimpleUploadedFile(name, content, 'text/plain')},
                                format='multipart')

    def test_replacing_a_cv_deletes_the_old_file(self):
        self.assertEqual(self._upload('first.txt').status_code, 200)
        self.profile.refresh_from_db()
        old = self.profile.cv.name
        self.assertTrue(self.profile.cv.storage.exists(old))
        self.assertEqual(self._upload('second.txt').status_code, 200)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.cv.storage.exists(old))
        self.assertIn('Python developer', self.profile.cv_text)

    def test_upload_refused_if_content_check_breaks(self):
        with mock.patch('magic.from_buffer', side_effect=RuntimeError('libmagic crashed')):
            res = self._upload('cv.txt')
        self.assertEqual(res.status_code, 400)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.cv)


class TeammateApplicantAccessTests(TestCase):
    def setUp(self):
        company = None
        self.recruiters = []
        for i in range(2):
            user = User.objects.create_user(email=f'r{i}@t.com', password=PASSWORD, full_name=f'R{i}',
                                            role=User.RECRUITER)
            if company is None:
                company = Company.objects.create(name='Team Co', created_by=user)
            RecruiterProfile.objects.create(user=user, company_name='Team Co', company=company,
                                            company_role=RecruiterProfile.OWNER if i == 0 else RecruiterProfile.MEMBER)
            self.recruiters.append(user)
        self.candidate = User.objects.create_user(email='hidden@t.com', password=PASSWORD, full_name='H',
                                                  role=User.CANDIDATE)
        CandidateProfile.objects.create(user=self.candidate, open_to_work=False, visibility='not_visible')
        job = Job.objects.create(recruiter=self.recruiters[0], company_name='Team Co', title='Engineer',
                                 description='Build things.', location='London', job_type='full_time',
                                 work_mode='remote', experience_level='mid')
        Application.objects.create(job=job, candidate=self.candidate)

    def test_teammate_can_view_applicant_to_team_job(self):
        client = APIClient()
        client.force_authenticate(user=self.recruiters[1])
        res = client.get(reverse('public_candidate', kwargs={'user_id': self.candidate.id}))
        self.assertEqual(res.status_code, 200)

    def test_outside_recruiter_still_cannot(self):
        outsider = User.objects.create_user(email='out@t.com', password=PASSWORD, full_name='O', role=User.RECRUITER)
        RecruiterProfile.objects.create(user=outsider, company_name='Other')
        client = APIClient()
        client.force_authenticate(user=outsider)
        res = client.get(reverse('public_candidate', kwargs={'user_id': self.candidate.id}))
        self.assertEqual(res.status_code, 404)


@override_settings(MEDIA_ROOT=MEDIA, STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})
class DeleteAccountRemovesCVTests(TestCase):
    """Deleting an account must also remove the uploaded CV file from storage."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email='gone@t.com', password=PASSWORD, full_name='Gone', role=User.CANDIDATE)
        self.profile = CandidateProfile.objects.create(user=self.user)
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_cv_file_removed_when_account_deleted(self):
        res = self.client.post(reverse('cv_upload'),
                               {'cv': SimpleUploadedFile('cv.txt', b'Python developer with Django experience.', 'text/plain')},
                               format='multipart')
        self.assertEqual(res.status_code, 200)
        self.profile.refresh_from_db()
        storage, name = self.profile.cv.storage, self.profile.cv.name
        self.assertTrue(storage.exists(name))

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(reverse('delete_account'), {'password': PASSWORD})
        self.assertEqual(res.status_code, 200)
        self.assertFalse(User.objects.filter(email='gone@t.com').exists())
        self.assertFalse(storage.exists(name))
