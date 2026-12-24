"""python manage.py evaluate_matching [--out DIR] [--charts]

Runs the offline matching evaluation (matching/evaluation/run.py) and
writes the results to docs/evaluation/. It does not touch the database.
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from matching.evaluation.run import make_charts, run


class Command(BaseCommand):
    help = 'Evaluate the matching engine against labelled fictional candidates (no database changes).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--out', default=str(Path(settings.BASE_DIR).parent / 'docs' / 'evaluation'),
            help='Folder for the results (default: docs/evaluation)',
        )
        parser.add_argument('--charts', action='store_true', help='Also draw PNG charts (needs matplotlib)')

    def handle(self, *args, **options):
        out_dir = Path(options['out'])
        report = run(out_dir)
        s = report['results']['realistic']['summary']
        self.stdout.write(self.style.SUCCESS(
            f"Evaluated {report['meta']['candidates']} candidates x {report['meta']['jobs']} jobs."
        ))
        for name in ['hybrid', 'text_only', 'skills_only', 'keyword', 'random']:
            self.stdout.write(
                f"  {name:<12} P@5 {s[name]['p_at_5']['mean']:.3f}   nDCG@10 {s[name]['ndcg_at_10']['mean']:.3f}"
            )
        if options['charts']:
            try:
                for path in make_charts(out_dir, report):
                    self.stdout.write(f'  chart: {path}')
            except ImportError:
                self.stdout.write(self.style.WARNING('  matplotlib is not installed; skipped the charts.'))
        self.stdout.write(f'Results written to {out_dir}')
