"""Who can open a job by its direct link, and when a view is counted."""
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import CandidateProfile, RecruiterProfile, User
from applications.models import Application
from jobs.models import Job


class JobDetailVisibilityTests(TestCase):
    def setUp(self):
        self.recruiter = User.objects.create_user(email='r@t.com', password='Harbour-Lantern-42', full_name='R',
                                                  role=User.RECRUITER)
        RecruiterProfile.objects.create(user=self.recruiter, company_name='Co')
        self.candidate = User.objects.create_user(email='c@t.com', password='Harbour-Lantern-42', full_name='C',
                                                  role=User.CANDIDATE)
        CandidateProfile.objects.create(user=self.candidate)
        self.job = Job.objects.create(recruiter=self.recruiter, company_name='Co', title='Engineer',
                                      description='Build things.', location='London', job_type='full_time',
                                      work_mode='remote', experience_level='mid')
        self.url = reverse('job_detail', kwargs={'pk': self.job.pk})

    def _get(self, user=None):
        client = APIClient()
        if user:
            client.force_authenticate(user=user)
        return client.get(self.url)

    def test_live_job_is_public_and_counts_a_view(self):
        self.assertEqual(self._get().status_code, 200)
        self.job.refresh_from_db()
        self.assertEqual(self.job.views_count, 1)

    def test_owner_views_are_not_counted(self):
        self._get(self.recruiter)
        self.job.refresh_from_db()
        self.assertEqual(self.job.views_count, 0)

    def test_deleted_job_is_gone_for_everyone(self):
        self.job.is_active = False
        self.job.deleted_at = timezone.now()
        self.job.save()
        for user in (None, self.candidate, self.recruiter):
            self.assertEqual(self._get(user).status_code, 404)

    def test_paused_job_visible_to_owner_and_applicants_only(self):
        Application.objects.create(job=self.job, candidate=self.candidate)
        self.job.is_active = False
        self.job.save()
        self.assertEqual(self._get().status_code, 404)
        self.assertEqual(self._get(self.recruiter).status_code, 200)
        self.assertEqual(self._get(self.candidate).status_code, 200)
        self.job.refresh_from_db()
        self.assertEqual(self.job.views_count, 0)   # paused jobs don't collect views
