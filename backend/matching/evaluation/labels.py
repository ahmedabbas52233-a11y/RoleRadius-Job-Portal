"""Relevance labels for the offline matching evaluation.

Each (candidate, job) pair gets a grade:
    2 = strong fit, 1 = partial fit, 0 = not a fit.

The labels come from written rules, so anyone can check and repeat them.
They are a starting point: the student reviews them by hand and can
override any pair in docs/evaluation/label_overrides.csv.

Main rules ("realistic" labels)
-------------------------------
1. Field: the job's category is one of the candidate's primary categories
   -> start at 2; one of their related categories -> start at 1;
   anything else -> 0 (and stop).
2. Seniority: if the job's level is two or more bands away from the
   candidate's experience, take 1 off.
3. Location: if the job is not remote, is in another city, and the
   candidate would not relocate, take 1 off.
4. Job type: if the candidate named the job types they want and this job
   is none of them, take 1 off.
Grades never go below 0.

Robustness check ("field-only" labels)
--------------------------------------
Rule 1 alone. Rules 2-4 use the same kind of information the RoleRadius
engine scores (level, location, job type), which could favour it. The
field-only labels remove that advantage, so the comparison is fairer to
the text-only and keyword methods.
"""
from __future__ import annotations

from matching.engine import EXPERIENCE_BAND_ORDER, _years_to_band

# Candidate bands include 'lead', which sits between senior and executive.
_LEVELS = EXPERIENCE_BAND_ORDER


def _city(location: str) -> str:
    return (location or '').split(',')[0].strip().lower()


def label_pair(candidate: dict, job: dict, field_only: bool = False) -> tuple[int, list[str]]:
    """Return (grade 0-2, reasons) for one candidate and one job (both plain dicts)."""
    category = job.get('category', '')
    if category in candidate['primary']:
        grade, reasons = 2, ['primary field']
    elif category in candidate['related']:
        grade, reasons = 1, ['related field']
    else:
        return 0, ['different field']
    if field_only:
        return grade, reasons

    profile = candidate['profile']

    band = _years_to_band(profile.get('experience_years'))
    level = job.get('experience_level')
    if band in _LEVELS and level in _LEVELS and abs(_LEVELS.index(band) - _LEVELS.index(level)) >= 2:
        grade -= 1
        reasons.append(f'seniority gap ({band} vs {level})')

    if job.get('work_mode') != 'remote' and not candidate['relocate']:
        cand_city = _city(profile.get('location', ''))
        job_city = _city(job.get('location', ''))
        if cand_city and job_city and cand_city != job_city:
            grade -= 1
            reasons.append(f'other city ({job_city}), will not relocate')

    wanted = profile.get('desired_job_types') or []
    if wanted and job.get('job_type') not in wanted:
        grade -= 1
        reasons.append(f'job type {job.get("job_type")} not wanted')

    return max(grade, 0), reasons
