from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import CandidateProfile, RecruiterProfile, User
from jobs.models import Job, SavedJob


def make_candidate(email='cand@test.com'):
    u = User.objects.create_user(email=email, full_name='Cand', password='pass123', role=User.CANDIDATE)
    CandidateProfile.objects.create(user=u)
    return u


def make_recruiter(email='rec@test.com', company='Acme'):
    u = User.objects.create_user(email=email, full_name='Rec', password='pass123', role=User.RECRUITER)
    RecruiterProfile.objects.create(user=u, company_name=company)
    return u


def make_job(recruiter, **kwargs):
    defaults = {
        'title': 'Software Engineer',
        'description': 'Build great software',
        'requirements': '3 years experience with Python',
        'skills_required': ['Python', 'Django'],
        'location': 'London, UK',
        'job_type': Job.FULL_TIME,
        'experience_level': Job.MID,
        'work_mode': Job.REMOTE,
        'company_name': 'Acme',
    }
    defaults.update(kwargs)
    return Job.objects.create(recruiter=recruiter, **defaults)


class JobListTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = make_recruiter()
        self.job = make_job(self.recruiter)

    def test_job_list_is_public(self):
        res = self.client.get(reverse('job_list'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_inactive_jobs_hidden_from_list(self):
        self.job.is_active = False
        self.job.save()
        res = self.client.get(reverse('job_list'))
        self.assertEqual(res.data['count'], 0)

    def test_search_by_title(self):
        make_job(self.recruiter, title='Data Scientist', description='ML stuff', requirements='ML exp')
        res = self.client.get(reverse('job_list'), {'search': 'Data Scientist'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [j['title'] for j in res.data['results']]
        self.assertIn('Data Scientist', titles)

    def test_filter_by_work_mode(self):
        make_job(self.recruiter, title='Onsite Job', work_mode=Job.ONSITE)
        res = self.client.get(reverse('job_list'), {'work_mode': 'remote'})
        for job in res.data['results']:
            self.assertEqual(job['work_mode'], 'remote')

    def test_job_detail_increments_view_count(self):
        initial_views = self.job.views_count
        self.client.get(reverse('job_detail', kwargs={'pk': self.job.pk}))
        self.job.refresh_from_db()
        self.assertEqual(self.job.views_count, initial_views + 1)


class JobCreateTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = make_recruiter()
        self.candidate = make_candidate()
        self.url = reverse('job_create')
        self.payload = {
            'title': 'New Role', 'description': 'Great role', 'requirements': 'Some exp',
            'skills_required': ['React'], 'location': 'London',
            'job_type': 'full_time', 'experience_level': 'mid', 'work_mode': 'remote',
        }

    def test_recruiter_can_create_job(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['title'], 'New Role')

    def test_candidate_cannot_create_job(self):
        self.client.force_authenticate(user=self.candidate)
        res = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_cannot_create_job(self):
        res = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class JobUpdateDeleteTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = make_recruiter()
        self.other_recruiter = make_recruiter(email='other@test.com', company='Other')
        self.job = make_job(self.recruiter)

    def test_recruiter_can_update_own_job(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {'title': 'Updated Title'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['title'], 'Updated Title')

    def test_recruiter_cannot_update_others_job(self):
        self.client.force_authenticate(user=self.other_recruiter)
        res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {'title': 'Hacked'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_toggle_job_active_status(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.post(reverse('job_toggle', kwargs={'pk': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['is_active'])

    def test_deleted_job_leaves_dashboard_and_cannot_be_republished(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.delete(reverse('job_delete', kwargs={'pk': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        mine = self.client.get(reverse('my_jobs')).data
        rows = mine.get('results', mine) if isinstance(mine, dict) else mine
        self.assertNotIn(str(self.job.pk), [str(j['id']) for j in rows])
        # Toggling it back to "Live" must not resurrect it
        res = self.client.post(reverse('job_toggle', kwargs={'pk': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class SaveJobTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.candidate = make_candidate()
        self.recruiter = make_recruiter()
        self.job = make_job(self.recruiter)

    def test_candidate_can_save_job(self):
        self.client.force_authenticate(user=self.candidate)
        res = self.client.post(reverse('save_job', kwargs={'pk': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['saved'])
        self.assertTrue(SavedJob.objects.filter(candidate=self.candidate, job=self.job).exists())

    def test_save_twice_unsaves(self):
        self.client.force_authenticate(user=self.candidate)
        self.client.post(reverse('save_job', kwargs={'pk': self.job.pk}))
        res = self.client.post(reverse('save_job', kwargs={'pk': self.job.pk}))
        self.assertFalse(res.data['saved'])

    def test_recruiter_cannot_save_job(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.post(reverse('save_job', kwargs={'pk': self.job.pk}))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class JobUpdateRescoresApplicationsTests(TestCase):
    """
    Regression test: batch_score_applications existed in matching/engine.py
    but nothing ever called it, so Application.match_score went stale the
    moment a recruiter edited a job's requirements. JobUpdateView now calls
    it after every save.
    """
    def setUp(self):
        from applications.models import Application
        self.client = APIClient()
        self.recruiter = make_recruiter()
        self.candidate = make_candidate()
        CandidateProfile.objects.filter(user=self.candidate).update(
            skills=['Python', 'Django'], headline='Backend developer',
            bio='Experienced with Python and Django APIs.',
        )
        self.job = make_job(
            self.recruiter,
            description='Looking for a chef with catering experience.',
            requirements='Cooking, food safety',
            skills_required=['Cooking'],
        )
        self.app = Application.objects.create(job=self.job, candidate=self.candidate, match_score=1.0)

    def test_updating_job_requirements_rescoring_changes_match_score(self):
        self.client.force_authenticate(user=self.recruiter)
        res = self.client.patch(
            reverse('job_update', kwargs={'pk': self.job.pk}),
            {
                'description': 'Looking for a Python Django backend developer.',
                'requirements': 'Python, Django, REST APIs',
                'skills_required': ['Python', 'Django'],
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.app.refresh_from_db()
        score = self.app.match_score
        if score is None:
            self.fail('match_score was not computed')
        self.assertGreater(score, 1.0)


class JobTypeChoicesConsistencyTests(TestCase):
    """
    CandidateProfile.JOB_TYPE_CHOICES is intentionally duplicated from
    Job.JOB_TYPE_CHOICES (see the comment in accounts/models.py for why:
    avoiding an accounts -> jobs model import). This test is the guard that
    duplication relies on -- if anyone edits one list without the other,
    this fails immediately instead of silently breaking job-type matching
    in matching/engine.py.
    """
    def test_candidate_and_job_type_choices_are_identical(self):
        from accounts.models import CandidateProfile
        job_codes = {c[0] for c in Job.JOB_TYPE_CHOICES}
        candidate_codes = {c[0] for c in CandidateProfile.JOB_TYPE_CHOICES}
        self.assertEqual(
            job_codes, candidate_codes,
            "Job.JOB_TYPE_CHOICES and CandidateProfile.JOB_TYPE_CHOICES have "
            "drifted apart -- update both together."
        )

    def test_candidate_and_job_type_labels_are_identical(self):
        from accounts.models import CandidateProfile
        self.assertEqual(
            dict(Job.JOB_TYPE_CHOICES), dict(CandidateProfile.JOB_TYPE_CHOICES),
            "Job type labels have drifted apart between Job and CandidateProfile."
        )


class JobListOrderingRegressionTests(TestCase):
    """
    Regression test: Django silently clears a model's Meta.ordering whenever
    .annotate() is called with an aggregate (documented ORM behavior) --
    _annotate_jobs() in jobs/views.py does exactly that, so job listings
    were at risk of non-deterministic pagination (a caller could see the
    same job twice, or skip one, across page boundaries) until an explicit
    .order_by('-created_at') was added back after the annotate call.
    """
    def test_recruiter_job_list_is_ordered_newest_first(self):
        import time
        recruiter = make_recruiter()
        client = APIClient()
        client.force_authenticate(user=recruiter)

        first = make_job(recruiter, title='Older Job')
        time.sleep(0.01)
        second = make_job(recruiter, title='Newer Job')

        res = client.get(reverse('my_jobs'))
        results = res.data.get('results', res.data) if isinstance(res.data, dict) else res.data
        ids_in_order = [r['id'] for r in results]
        self.assertEqual(
            ids_in_order.index(str(second.id)),
            ids_in_order.index(str(first.id)) - 1,
            "Newer job should appear before the older job (Meta.ordering = -created_at)."
        )

    def test_public_job_list_is_ordered_newest_first(self):
        import time
        recruiter = make_recruiter()
        client = APIClient()

        first = make_job(recruiter, title='Older Public Job')
        time.sleep(0.01)
        second = make_job(recruiter, title='Newer Public Job')

        res = client.get(reverse('job_list'))
        results = res.data.get('results', res.data) if isinstance(res.data, dict) else res.data
        ids_in_order = [r['id'] for r in results]
        self.assertEqual(
            ids_in_order.index(str(second.id)),
            ids_in_order.index(str(first.id)) - 1,
        )
