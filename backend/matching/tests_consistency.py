"""A candidate/job pair must get the same score on every screen."""
from django.core.cache import cache
from django.test import TestCase

from accounts.models import CandidateProfile, RecruiterProfile, User
from jobs.models import Job
from matching.engine import (
    compute_match_breakdown,
    get_matched_candidates_for_job,
    get_matched_jobs_for_candidate,
)


class ScoreConsistencyTests(TestCase):
    def setUp(self):
        cache.clear()
        recruiter = User.objects.create_user(email='rec@c.test', password='x-Very-Long-9', full_name='Rec',
                                             role=User.RECRUITER)
        RecruiterProfile.objects.create(user=recruiter, company_name='Co')
        self.jobs = [
            Job.objects.create(recruiter=recruiter, company_name='Co', title=t, description=d, requirements=r,
                               skills_required=s, work_mode='remote', experience_level='mid', location='London, UK',
                               salary_min=40000, salary_max=60000, job_type='full_time')
            for t, d, r, s in [
                ('Data Scientist', 'Build machine learning models in Python with pandas.', 'Python, SQL',
                 ['Python', 'SQL', 'Pandas']),
                ('Frontend Developer', 'Build React interfaces with TypeScript.', 'React, CSS', ['React', 'TypeScript']),
                ('Nurse', 'Care for patients on a busy ward.', 'NMC registration', ['Patient care']),
            ]
        ]
        self.users = []
        for i, (headline, skills) in enumerate([('Data analyst', ['Python', 'SQL']),
                                                ('React developer', ['React', 'CSS'])]):
            user = User.objects.create_user(email=f'c{i}@c.test', password='x-Very-Long-9', full_name=f'C{i}',
                                            role=User.CANDIDATE)
            CandidateProfile.objects.create(user=user, headline=headline, bio=headline, skills=skills,
                                            location='London, UK', experience_years=3, open_to_work=True)
            self.users.append(user)

    def test_same_score_on_every_screen(self):
        for user in self.users:
            ranked = {r['job'].id: r['score'] for r in get_matched_jobs_for_candidate(user, top_n=10, min_score=0)}
            for job in self.jobs:
                single = compute_match_breakdown(user, job)['score']
                self.assertAlmostEqual(ranked[job.id], single, places=6, msg=f'{user.email} / {job.title}')
                for_job = {r['profile'].user_id: r['score']
                           for r in get_matched_candidates_for_job(job, top_n=10, min_score=0)}
                self.assertAlmostEqual(for_job[user.id], single, places=6, msg=f'{job.title} / {user.email}')
