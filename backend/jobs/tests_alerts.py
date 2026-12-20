"""Job alerts: open-to-work candidates who match a new job get an email."""
from django.core import mail
from django.core.cache import cache
from django.test import TestCase

from accounts.models import CandidateProfile, RecruiterProfile, User
from jobs.models import Job

PASSWORD = 'Harbour-Lantern-42'


class JobAlertTests(TestCase):
    def setUp(self):
        cache.clear()
        self.recruiter = User.objects.create_user(email='r@alerts.test', password=PASSWORD, full_name='R',
                                                  role=User.RECRUITER)
        RecruiterProfile.objects.create(user=self.recruiter, company_name='DataCo')

    def _candidate(self, email, skills, open_to_work=True, headline='Data scientist'):
        user = User.objects.create_user(email=email, password=PASSWORD, full_name=email.split('@')[0],
                                        role=User.CANDIDATE)
        CandidateProfile.objects.create(
            user=user, headline=headline, bio=f'{headline} working with {", ".join(skills)}.', skills=skills,
            location='London, UK', experience_years=4, open_to_work=open_to_work,
            desired_job_types=['full_time'], desired_salary_min=45000, desired_salary_max=65000)
        cache.clear()   # new profiles must be visible to the cached candidate corpus
        return user

    def _post_job(self, **overrides):
        fields = {
            'recruiter': self.recruiter, 'company_name': 'DataCo', 'title': 'Data Scientist',
            'description': 'Build machine learning models in Python with pandas, scikit-learn and SQL.',
            'requirements': 'Python, SQL, machine learning, pandas', 'skills_required': ['Python', 'SQL', 'Pandas'],
            'location': 'London, UK', 'work_mode': 'hybrid', 'experience_level': 'mid',
            'job_type': 'full_time', 'salary_min': 50000, 'salary_max': 60000,
        }
        fields.update(overrides)
        return Job.objects.create(**fields)

    def test_matching_candidate_is_emailed(self):
        match = self._candidate('match@alerts.test', ['Python', 'SQL', 'Pandas', 'Machine Learning'])
        job = self._post_job()
        recipients = [m.to[0] for m in mail.outbox]
        self.assertIn(match.email, recipients)
        email = next(m for m in mail.outbox if m.to == [match.email])
        self.assertIn(job.title, email.subject)
        self.assertIn(f'/jobs/{job.id}', email.body)

    def test_candidate_not_open_to_work_is_not_emailed(self):
        hidden = self._candidate('hidden@alerts.test', ['Python', 'SQL', 'Pandas'], open_to_work=False)
        self._post_job()
        self.assertNotIn(hidden.email, [m.to[0] for m in mail.outbox])

    def test_unrelated_candidate_is_not_emailed(self):
        nurse = self._candidate('nurse@alerts.test', ['Patient care', 'Wound care'], headline='Registered nurse')
        self._post_job()
        self.assertNotIn(nurse.email, [m.to[0] for m in mail.outbox])

    def test_editing_or_posting_paused_jobs_sends_nothing(self):
        self._candidate('match2@alerts.test', ['Python', 'SQL', 'Pandas', 'Machine Learning'])
        self._post_job(is_active=False)
        self.assertEqual(len(mail.outbox), 0)
        job = self._post_job()
        sent = len(mail.outbox)
        job.title = 'Senior Data Scientist'
        job.save()
        self.assertEqual(len(mail.outbox), sent)
