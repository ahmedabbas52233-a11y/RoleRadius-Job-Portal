"""Offline evaluation of the RoleRadius matching engine.

What it does
------------
1. Takes the 79 demo jobs from the seed_jobs command and the fictional
   candidates in candidates.py. Nothing is read from or written to the
   database, so the results are the same on every machine.
2. Labels every candidate-job pair (labels.py), applying any hand
   overrides from label_overrides.csv.
3. Ranks all jobs for each candidate with several methods:
     hybrid       -- RoleRadius as built (engine WEIGHTS)
     text_only    -- TF-IDF cosine similarity alone
     skills_only  -- skill-list overlap alone (with synonyms)
     keyword      -- share of the candidate's skills found in the job text,
                     like a keyword search
     random       -- random order, averaged over many shuffles
   plus an ablation (hybrid with one factor removed at a time) and a
   sensitivity check on the text weight.
4. Scores each ranking with precision@5, precision@10, nDCG@10, MRR and
   "irrelevant jobs in the top 5" (metrics.py).

The text and structured scores come from the engine's own functions, so
the hybrid score here is the score RoleRadius shows for the same profile
and job when the database holds the demo jobs.
"""
from __future__ import annotations

import csv
import json
import random
import statistics
import time
from pathlib import Path

from scipy.sparse import csr_matrix
from scipy.stats import wilcoxon
from sklearn.metrics.pairwise import cosine_similarity

from accounts.models import CandidateProfile
from jobs.management.commands.seed_jobs import JOBS
from jobs.models import Job
from matching.engine import (
    WEIGHTS,
    _combine,
    _structured_signals,
    clean_text,
    make_job_vectorizer,
)

from . import metrics
from .candidates import CANDIDATES
from .labels import label_pair

FACTORS = ['text', 'skills', 'location', 'experience', 'job_type', 'salary']
SIGNAL_KEY = {
    'skills': 'skills_score', 'location': 'location_score', 'experience': 'experience_score',
    'job_type': 'job_type_score', 'salary': 'salary_score',
}
METRICS = ['p_at_5', 'p_at_10', 'ndcg_at_10', 'mrr', 'irrelevant_at_5']
METRIC_NAMES = {
    'p_at_5': 'Precision@5', 'p_at_10': 'Precision@10', 'ndcg_at_10': 'nDCG@10',
    'mrr': 'MRR', 'irrelevant_at_5': 'Irrelevant in top 5',
}
RANDOM_SHUFFLES = 500
BOOTSTRAP_SAMPLES = 2000
SEED = 42


# -- Data ----------------------------------------------------------------------

_JOB_MODEL_FIELDS = {f.name for f in Job._meta.get_fields()}


def load_jobs() -> list[tuple[dict, Job]]:
    """The demo jobs as (plain dict, unsaved Job) pairs."""
    jobs = []
    for data in JOBS:
        fields = {k: v for k, v in data.items() if k in _JOB_MODEL_FIELDS}
        jobs.append((data, Job(**fields)))
    return jobs


def load_candidates() -> list[tuple[dict, CandidateProfile]]:
    """The evaluation candidates as (plain dict, unsaved CandidateProfile) pairs."""
    return [(c, CandidateProfile(**c['profile'])) for c in CANDIDATES]


def load_overrides(path: Path) -> dict[tuple[str, str], int]:
    """Hand-made label corrections: (candidate key, job title) -> grade."""
    if not path.exists():
        return {}
    overrides = {}
    with path.open(newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row.get('candidate') and row.get('job_title') and row.get('grade', '').strip():
                overrides[(row['candidate'].strip(), row['job_title'].strip())] = int(row['grade'])
    return overrides


# -- Scoring -------------------------------------------------------------------

def keyword_score(candidate_skills: list, job_text: str) -> float:
    """Share of the candidate's skills that appear as words in the job text."""
    skills = [clean_text(s) for s in candidate_skills if isinstance(s, str) and s.strip()]
    if not skills:
        return 0.0
    padded = f' {job_text} '
    return sum(1 for s in skills if s and f' {s} ' in padded) / len(skills)


def weighted(components: dict, weights: dict) -> float:
    return sum(weights[f] * components[f] for f in FACTORS)


def score_all(jobs, candidates):
    """Component scores for every pair: {candidate key: [component dict per job]}."""
    job_texts = [clean_text(job.get_combined_text()) for _, job in jobs]
    vectorizer = make_job_vectorizer()
    job_matrix = csr_matrix(vectorizer.fit_transform(job_texts))

    table, timings = {}, []
    for cand, profile in candidates:
        start = time.perf_counter()
        cand_vec = csr_matrix(vectorizer.transform([clean_text(profile.get_skills_text())]))
        text_sims = cosine_similarity(cand_vec, job_matrix)[0]
        rows = []
        for (data, job), text_sim, job_text in zip(jobs, text_sims, job_texts, strict=True):
            signals = _structured_signals(job, profile)
            comp = {'text': float(text_sim)}
            comp.update({f: signals[SIGNAL_KEY[f]] for f in FACTORS if f != 'text'})
            comp['engine_score'] = _combine(float(text_sim), signals)
            comp['keyword'] = keyword_score(profile.skills, job_text)
            comp['title'] = data['title']
            rows.append(comp)
        timings.append((time.perf_counter() - start) * 1000)
        table[cand['key']] = rows
    return table, timings


def rank(rows: list[dict], score) -> list[int]:
    """Job indexes ordered best first; ties broken by job title so results repeat exactly."""
    return sorted(range(len(rows)), key=lambda i: (-score(rows[i]), rows[i]['title']))


def evaluate_ranking(order: list[int], grades: list[int]) -> dict:
    ranked = [grades[i] for i in order]
    return {
        'p_at_5': metrics.precision_at_k(ranked, 5),
        'p_at_10': metrics.precision_at_k(ranked, 10),
        'ndcg_at_10': metrics.ndcg_at_k(ranked, 10),
        'mrr': metrics.reciprocal_rank(ranked),
        'irrelevant_at_5': metrics.irrelevant_at_k(ranked, 5),
    }


def random_baseline(grades: list[int], rng: random.Random) -> dict:
    totals = dict.fromkeys(METRICS, 0.0)
    idx = list(range(len(grades)))
    for _ in range(RANDOM_SHUFFLES):
        rng.shuffle(idx)
        for m, v in evaluate_ranking(idx, grades).items():
            totals[m] += v
    return {m: v / RANDOM_SHUFFLES for m, v in totals.items()}


def without(factor: str) -> dict:
    """Engine weights with one factor removed and the rest scaled back up to 1."""
    rest = {f: w for f, w in WEIGHTS.items() if f != factor}
    total = sum(rest.values())
    return {f: (0.0 if f == factor else rest[f] / total) for f in FACTORS}


def with_text_weight(w: float) -> dict:
    """Engine weights with the text weight set to w and the others scaled to fill 1 - w."""
    others = {f: WEIGHTS[f] for f in FACTORS if f != 'text'}
    total = sum(others.values())
    return {'text': w, **{f: others[f] / total * (1 - w) for f in others}}


# -- Statistics ----------------------------------------------------------------

def mean_ci(values: list[float], rng: random.Random) -> tuple[float, float, float]:
    """Mean and a 95% bootstrap confidence interval."""
    n = len(values)
    means = sorted(
        statistics.fmean(rng.choice(values) for _ in range(n)) for _ in range(BOOTSTRAP_SAMPLES)
    )
    return statistics.fmean(values), means[int(0.025 * BOOTSTRAP_SAMPLES)], means[int(0.975 * BOOTSTRAP_SAMPLES) - 1]


def paired_test(a: list[float], b: list[float]) -> dict:
    """Wilcoxon signed-rank test on per-candidate scores (paired, two-sided)."""
    diffs = [x - y for x, y in zip(a, b, strict=True)]
    wins = sum(d > 0 for d in diffs)
    losses = sum(d < 0 for d in diffs)
    if wins + losses == 0:
        return {'wins': 0, 'ties': len(diffs), 'losses': 0, 'p_value': 1.0}
    p_value = float(wilcoxon(a, b, zero_method='wilcox').pvalue)
    return {'wins': wins, 'ties': len(diffs) - wins - losses, 'losses': losses, 'p_value': p_value}


# -- Main ----------------------------------------------------------------------

def run(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = load_jobs()
    candidates = load_candidates()
    overrides = load_overrides(out_dir / 'label_overrides.csv')

    # Labels
    labels, label_rows = {'realistic': {}, 'field_only': {}}, []
    for cand, _ in candidates:
        real, field = [], []
        for data, _ in jobs:
            grade, reasons = label_pair(cand, data)
            override = overrides.get((cand['key'], data['title']))
            if override is not None:
                reasons = reasons + [f'hand override: {grade} -> {override}']
                grade = override
            real.append(grade)
            field.append(label_pair(cand, data, field_only=True)[0])
            label_rows.append({
                'candidate': cand['key'], 'job_title': data['title'], 'category': data['category'],
                'grade': grade, 'reasons': '; '.join(reasons),
            })
        labels['realistic'][cand['key']] = real
        labels['field_only'][cand['key']] = field

    table, timings = score_all(jobs, candidates)

    # Sanity check: the hybrid weights here reproduce the engine's own score.
    for rows in table.values():
        for comp in rows:
            assert abs(round(weighted(comp, WEIGHTS) * 100, 2) - comp['engine_score']) < 0.01

    methods = {
        'hybrid': lambda c: weighted(c, WEIGHTS),
        'text_only': lambda c: c['text'],
        'skills_only': lambda c: c['skills'],
        'keyword': lambda c: c['keyword'],
    }
    for factor in FACTORS:
        w = without(factor)
        methods[f'without_{factor}'] = lambda c, w=w: weighted(c, w)
    sensitivity_weights = [round(0.1 * i, 1) for i in range(9)]
    for tw in sensitivity_weights:
        w = with_text_weight(tw)
        methods[f'text_weight_{tw}'] = lambda c, w=w: weighted(c, w)

    rng = random.Random(SEED)
    results = {}
    for label_set, grades_by_cand in labels.items():
        per_method = {}
        for name, score in methods.items():
            per_method[name] = {
                key: evaluate_ranking(rank(table[key], score), grades_by_cand[key])
                for key in table
            }
        per_method['random'] = {
            key: random_baseline(grades_by_cand[key], rng) for key in table
        }
        # Ceiling: the labels' own order. Many candidates have fewer than five
        # strong fits, so even a perfect ranking cannot reach precision@5 = 1.
        per_method['ideal'] = {
            key: evaluate_ranking(
                sorted(range(len(table[key])), key=lambda i, k=key: (-grades_by_cand[k][i], table[k][i]['title'])),
                grades_by_cand[key],
            )
            for key in table
        }
        summary = {}
        for name, per_cand in per_method.items():
            summary[name] = {}
            for m in METRICS:
                values = [per_cand[k][m] for k in table]
                mean, lo, hi = mean_ci(values, rng)
                summary[name][m] = {'mean': mean, 'ci_low': lo, 'ci_high': hi}
        tests = {}
        for other in ['text_only', 'skills_only', 'keyword', 'random']:
            tests[other] = paired_test(
                [per_method['hybrid'][k]['ndcg_at_10'] for k in table],
                [per_method[other][k]['ndcg_at_10'] for k in table],
            )
        results[label_set] = {'summary': summary, 'per_candidate': per_method, 'tests_ndcg_at_10': tests}

    # Worked examples: top 5 for two candidates, hybrid against text only.
    examples = {}
    for key in ['graduate-python', 'data-scientist-mid', 'senior-fullstack']:
        grades = labels['realistic'][key]
        rows = table[key]
        examples[key] = {}
        for name in ['hybrid', 'text_only']:
            order = rank(rows, methods[name])[:5]
            examples[key][name] = [
                {'job': rows[i]['title'], 'score': round(methods[name](rows[i]) * 100, 1), 'grade': grades[i]}
                for i in order
            ]

    meta = {
        'jobs': len(jobs), 'candidates': len(candidates),
        'pairs': len(jobs) * len(candidates),
        'label_counts': {
            ls: {g: sum(gs.count(g) for gs in by.values()) for g in (0, 1, 2)}
            for ls, by in labels.items()
        },
        'overrides_applied': len(overrides),
        'weights': WEIGHTS,
        'ms_per_candidate_median': statistics.median(timings),
        'random_shuffles': RANDOM_SHUFFLES, 'bootstrap_samples': BOOTSTRAP_SAMPLES, 'seed': SEED,
    }
    report = {'meta': meta, 'results': results, 'examples': examples,
              'sensitivity_text_weights': sensitivity_weights}

    _write_outputs(out_dir, report, label_rows, table)
    return report


# -- Output --------------------------------------------------------------------

def _fmt(stat: dict, metric: str) -> str:
    if metric == 'irrelevant_at_5':
        return f"{stat['mean']:.2f} ({stat['ci_low']:.2f}\u2013{stat['ci_high']:.2f})"
    return f"{stat['mean']:.3f} ({stat['ci_low']:.3f}\u2013{stat['ci_high']:.3f})"


def _table(summary: dict, names: list[tuple[str, str]]) -> list[str]:
    lines = ['| Method | ' + ' | '.join(METRIC_NAMES[m] for m in METRICS) + ' |',
             '|---|' + '---|' * len(METRICS)]
    for key, label in names:
        lines.append(f'| {label} | ' + ' | '.join(_fmt(summary[key][m], m) for m in METRICS) + ' |')
    return lines


def _write_outputs(out_dir: Path, report: dict, label_rows: list[dict], table: dict) -> None:
    (out_dir / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')

    with (out_dir / 'labels.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['candidate', 'job_title', 'category', 'grade', 'reasons'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(label_rows)

    overrides = out_dir / 'label_overrides.csv'
    if not overrides.exists():
        overrides.write_text('candidate,job_title,grade,note\n', encoding='utf-8')

    with (out_dir / 'per_candidate.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['labels', 'method', 'candidate'] + METRICS)
        for label_set, res in report['results'].items():
            for method in ['ideal', 'hybrid', 'text_only', 'skills_only', 'keyword', 'random']:
                for cand, vals in res['per_candidate'][method].items():
                    writer.writerow([label_set, method, cand] + [round(vals[m], 4) for m in METRICS])

    meta = report['meta']
    main = [('ideal', 'Best possible (perfect ranking)'), ('hybrid', 'RoleRadius hybrid (as built)'), ('text_only', 'TF-IDF text only'),
            ('skills_only', 'Skills overlap only'), ('keyword', 'Keyword search on skills'),
            ('random', 'Random order')]
    ablation = [('hybrid', 'All six factors')] + [(f'without_{f}', f'Without {f.replace("_", " ")}') for f in FACTORS]
    md = [
        '# Matching evaluation results',
        '',
        'Generated by `python manage.py evaluate_matching`. Do not edit by hand: re-run the command.',
        '',
        f"- {meta['candidates']} fictional candidates \u00d7 {meta['jobs']} demo jobs = {meta['pairs']} labelled pairs",
        (f"- Realistic labels: {meta['label_counts']['realistic'][2]} strong fits, "
         f"{meta['label_counts']['realistic'][1]} partial, {meta['label_counts']['realistic'][0]} not a fit"),
        f"- Hand overrides applied: {meta['overrides_applied']}",
        "- Engine weights: " + ', '.join(f'{k} {v:.2f}' for k, v in meta['weights'].items()),
        (f"- Median time to score and rank all jobs for one candidate: {meta['ms_per_candidate_median']:.1f} ms "
         '(in memory, without database or network time)'),
        ('- Figures are means over candidates with 95% bootstrap confidence intervals in brackets. '
         'Higher is better, except "Irrelevant in top 5". "Best possible" is the ceiling: '
         'most candidates have fewer than 5 strong-fit jobs, so precision cannot reach 1.'),
        '',
        '## 1. RoleRadius against simpler methods (realistic labels)',
        '',
        *_table(report['results']['realistic']['summary'], main),
        '',
        '## 2. Robustness check: field-only labels',
        '',
        'These labels ignore seniority, location and job type, which the hybrid engine also scores.',
        '',
        *_table(report['results']['field_only']['summary'], main),
        '',
        '## 3. Is the difference real? Paired Wilcoxon signed-rank test on nDCG@10',
        '',
        '| Labels | RoleRadius against | Candidates better | Same | Worse | p-value |',
        '|---|---|---|---|---|---|',
    ]
    for label_set, res in report['results'].items():
        for other, t in res['tests_ndcg_at_10'].items():
            md.append(f"| {label_set.replace('_', ' ')} | {other.replace('_', ' ')} | {t['wins']} | {t['ties']} | {t['losses']} | {t['p_value']:.4f} |")
    md += ['', '## 4. Ablation: removing one factor at a time (realistic labels)', '',
           'The removed weight is shared out between the other factors in proportion.', '',
           *_table(report['results']['realistic']['summary'], ablation), '',
           '## 5. Sensitivity to the text weight (realistic labels, nDCG@10)', '',
           '| Text weight | nDCG@10 realistic | nDCG@10 field-only |', '|---|---|---|']
    for tw in report['sensitivity_text_weights']:
        r = report['results']['realistic']['summary'][f'text_weight_{tw}']['ndcg_at_10']['mean']
        fo = report['results']['field_only']['summary'][f'text_weight_{tw}']['ndcg_at_10']['mean']
        mark = ' (as built)' if abs(tw - WEIGHTS['text']) < 1e-9 else ''
        md.append(f'| {tw:.1f}{mark} | {r:.3f} | {fo:.3f} |')
    md += ['', '## 6. Worked examples: top 5 jobs (grade 2 = strong fit, 1 = partial, 0 = not a fit)', '']
    for cand, by_method in report['examples'].items():
        md += [f'**{cand}**', '', '| Rank | RoleRadius hybrid | Grade | Text only | Grade |', '|---|---|---|---|---|']
        for i, (h, t) in enumerate(zip(by_method['hybrid'], by_method['text_only'], strict=True), start=1):
            md.append(f"| {i} | {h['job']} ({h['score']}) | {h['grade']} | {t['job']} ({t['score']}) | {t['grade']} |")
        md.append('')
    (out_dir / 'results.md').write_text('\n'.join(md), encoding='utf-8')


def make_charts(out_dir: Path, report: dict) -> list[Path]:
    """Optional PNG charts (needs matplotlib: pip install matplotlib)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    written = []
    summary = report['results']['realistic']['summary']
    names = [('hybrid', 'RoleRadius\nhybrid'), ('text_only', 'Text\nonly'), ('skills_only', 'Skills\nonly'),
             ('keyword', 'Keyword\nsearch'), ('random', 'Random')]
    fig, ax = plt.subplots(figsize=(7, 4))
    means = [summary[k]['ndcg_at_10']['mean'] for k, _ in names]
    errs = [[summary[k]['ndcg_at_10']['mean'] - summary[k]['ndcg_at_10']['ci_low'] for k, _ in names],
            [summary[k]['ndcg_at_10']['ci_high'] - summary[k]['ndcg_at_10']['mean'] for k, _ in names]]
    colours = ['#3366cc'] + ['#9aa5b1'] * (len(names) - 1)
    ax.bar([n for _, n in names], means, yerr=errs, capsize=4, color=colours)
    ax.set_ylabel('nDCG@10 (mean, 95% CI)')
    ax.set_ylim(0, 1)
    ax.set_title('Ranking quality by method (realistic labels)')
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout()
    path = out_dir / 'chart_methods_ndcg.png'
    fig.savefig(path, dpi=200)
    plt.close(fig)
    written.append(path)

    fig, ax = plt.subplots(figsize=(7, 4))
    tws = report['sensitivity_text_weights']
    for label_set, style in [('realistic', '-o'), ('field_only', '--s')]:
        s = report['results'][label_set]['summary']
        ax.plot(tws, [s[f'text_weight_{t}']['ndcg_at_10']['mean'] for t in tws], style,
                label=label_set.replace('_', '-') + ' labels')
    ax.axvline(WEIGHTS['text'], color='#999999', linestyle=':', label='as built (0.4)')
    ax.set_xlabel('Text weight (other factors scaled to fill the rest)')
    ax.set_ylabel('nDCG@10 (mean)')
    ax.set_ylim(0, 1)
    ax.set_title('Sensitivity of ranking quality to the text weight')
    ax.legend(frameon=False)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout()
    path = out_dir / 'chart_text_weight.png'
    fig.savefig(path, dpi=200)
    plt.close(fig)
    written.append(path)
    return written
