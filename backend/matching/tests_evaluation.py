"""Tests for the offline matching evaluation (matching/evaluation)."""
import csv
import json
import tempfile
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase

from matching.evaluation import metrics, run
from matching.evaluation.candidates import CANDIDATES
from matching.evaluation.labels import label_pair


class MetricTests(SimpleTestCase):
    def test_precision_counts_only_strong_fits(self):
        self.assertEqual(metrics.precision_at_k([2, 1, 0, 2, 2], 5), 0.6)
        self.assertEqual(metrics.precision_at_k([1, 1, 1], 3), 0.0)

    def test_irrelevant_counts_grade_zero(self):
        self.assertEqual(metrics.irrelevant_at_k([0, 1, 0, 2, 0, 0], 5), 3)

    def test_reciprocal_rank_is_first_strong_fit(self):
        self.assertEqual(metrics.reciprocal_rank([1, 0, 2, 2]), 1 / 3)
        self.assertEqual(metrics.reciprocal_rank([1, 0, 0]), 0.0)

    def test_ndcg_is_one_for_the_ideal_order_and_lower_otherwise(self):
        self.assertAlmostEqual(metrics.ndcg_at_k([2, 2, 1, 0], 4), 1.0)
        self.assertLess(metrics.ndcg_at_k([0, 1, 2, 2], 4), 1.0)
        self.assertEqual(metrics.ndcg_at_k([0, 0, 0], 3), 0.0)

    def test_dcg_matches_a_hand_calculation(self):
        # (2^2-1)/log2(2) + (2^1-1)/log2(3) = 3 + 0.6309...
        self.assertAlmostEqual(metrics.dcg_at_k([2, 1], 2), 3 + 1 / 1.5849625007, places=6)


def _cand(**overrides):
    cand = {
        'key': 'test', 'primary': ['Data Science'], 'related': ['Healthcare Technology'], 'relocate': False,
        'profile': {'experience_years': 3, 'location': 'Manchester, UK', 'desired_job_types': ['full_time']},
    }
    cand.update(overrides)
    return cand


def _job(**overrides):
    job = {'category': 'Data Science', 'experience_level': 'mid', 'work_mode': 'hybrid',
           'location': 'Manchester, UK', 'job_type': 'full_time'}
    job.update(overrides)
    return job


class LabelRuleTests(SimpleTestCase):
    def test_field_sets_the_starting_grade(self):
        self.assertEqual(label_pair(_cand(), _job())[0], 2)
        self.assertEqual(label_pair(_cand(), _job(category='Healthcare Technology'))[0], 1)
        self.assertEqual(label_pair(_cand(), _job(category='Legal Services'))[0], 0)

    def test_large_seniority_gap_costs_one_grade(self):
        self.assertEqual(label_pair(_cand(), _job(experience_level='senior'))[0], 2)  # one band away
        self.assertEqual(label_pair(_cand(), _job(experience_level='executive'))[0], 1)

    def test_other_city_costs_one_grade_unless_remote_or_willing_to_move(self):
        self.assertEqual(label_pair(_cand(), _job(location='London, UK'))[0], 1)
        self.assertEqual(label_pair(_cand(), _job(location='London, UK', work_mode='remote'))[0], 2)
        self.assertEqual(label_pair(_cand(relocate=True), _job(location='London, UK'))[0], 2)

    def test_unwanted_job_type_costs_one_grade_and_grades_stop_at_zero(self):
        self.assertEqual(label_pair(_cand(), _job(job_type='internship'))[0], 1)
        worst = _job(category='Healthcare Technology', job_type='internship', location='London, UK')
        self.assertEqual(label_pair(_cand(), worst)[0], 0)

    def test_field_only_labels_ignore_the_other_rules(self):
        worst = _job(job_type='internship', location='London, UK', experience_level='executive')
        self.assertEqual(label_pair(_cand(), worst, field_only=True)[0], 2)

    def test_every_candidate_has_at_least_one_strong_fit(self):
        jobs = [data for data, _ in run.load_jobs()]
        for cand in CANDIDATES:
            grades = [label_pair(cand, job)[0] for job in jobs]
            self.assertIn(2, grades, cand['key'])


@mock.patch.object(run, 'RANDOM_SHUFFLES', 20)
@mock.patch.object(run, 'BOOTSTRAP_SAMPLES', 50)
class EvaluationRunTests(SimpleTestCase):
    """The whole evaluation runs without the database and writes its files."""

    def test_command_writes_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            call_command('evaluate_matching', out=tmp, stdout=mock.MagicMock())
            out = Path(tmp)
            for name in ['results.json', 'results.md', 'labels.csv', 'per_candidate.csv', 'label_overrides.csv']:
                self.assertTrue((out / name).exists(), name)
            report = json.loads((out / 'results.json').read_text(encoding='utf-8'))
            summary = report['results']['realistic']['summary']
            self.assertEqual(report['meta']['pairs'], report['meta']['jobs'] * report['meta']['candidates'])
            self.assertAlmostEqual(summary['ideal']['ndcg_at_10']['mean'], 1.0)
            self.assertGreater(summary['hybrid']['ndcg_at_10']['mean'], summary['random']['ndcg_at_10']['mean'])

    def test_hand_overrides_replace_the_rule_grade(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'label_overrides.csv').write_text(
                'candidate,job_title,grade,note\ngraduate-python,Finance Intern \u2014 Technology,1,tech internship\n',
                encoding='utf-8',
            )
            report = run.run(out)
            self.assertEqual(report['meta']['overrides_applied'], 1)
            with (out / 'labels.csv').open(encoding='utf-8') as f:
                row = next(r for r in csv.DictReader(f)
                           if r['candidate'] == 'graduate-python' and r['job_title'] == 'Finance Intern \u2014 Technology')
            self.assertEqual(row['grade'], '1')
            self.assertIn('hand override', row['reasons'])
