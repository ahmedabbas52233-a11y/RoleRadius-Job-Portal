# Matching evaluation

An offline evaluation of how well RoleRadius ranks jobs for a candidate,
compared with simpler methods. It uses no real people and no personal data,
and it does not touch the database.

The results are in [`results.md`](results.md).

## Run it

From `backend/`, with the virtual environment active:

```
python manage.py evaluate_matching
python manage.py evaluate_matching --charts   # also draws PNG charts; needs: pip install matplotlib
```

The command takes about 15 seconds and rewrites the files in this folder.
Apart from the timing line, the results are identical on every run.

## What it does

1. **Jobs:** the 79 demo jobs from `seed_jobs` (14 companies, 17 categories).
2. **Candidates:** 24 fictional profiles in
   `backend/matching/evaluation/candidates.py`. They cover every category,
   levels from graduate to senior, ten cities, and some deliberately
   incomplete profiles (no salary, no location, or almost no skills).
3. **Labels:** every candidate-job pair (1,896 pairs) is graded 2 (strong
   fit), 1 (partial fit) or 0 (not a fit) by the written rules in
   `backend/matching/evaluation/labels.py`, based on field, seniority,
   location and job type. Every grade and its reasons are in
   [`labels.csv`](labels.csv).
4. **Methods compared:**

   | Method | What it ranks by |
   |---|---|
   | Best possible | The labels themselves: the ceiling |
   | RoleRadius hybrid | The engine as built: text 40%, skills 25%, location 15%, experience 10%, job type 5%, salary 5% |
   | TF-IDF text only | Cosine similarity of the profile text and the job text |
   | Skills overlap only | Share of the job's required skills the candidate has (with synonyms) |
   | Keyword search on skills | Share of the candidate's skills that appear as words in the job text |
   | Random order | Average of 500 random shuffles |

   Plus an **ablation** (the hybrid with each factor removed in turn) and a
   **sensitivity check** on the text weight from 0 to 0.8.
5. **Metrics,** per candidate, then averaged:

   | Metric | Meaning |
   |---|---|
   | Precision@5, @10 | Share of the top 5 or 10 jobs that are strong fits |
   | nDCG@10 | Quality of the top-10 order, using the 0/1/2 grades; 1 = perfect |
   | MRR | 1 / position of the first strong fit |
   | Irrelevant in top 5 | How many of the first five jobs are not a fit at all |

6. **Statistics:** 95% bootstrap confidence intervals (2,000 resamples) and a
   paired Wilcoxon signed-rank test on nDCG@10 between RoleRadius and each
   other method.

The hybrid scores come from the engine's own functions (`_structured_signals`,
`_combine`, `make_job_vectorizer`). The command checks that its hybrid score
matches the engine's score for every pair.

## Two sets of labels

- **Realistic labels** use field, seniority, location and job type, which is
  what a careers adviser would weigh.
- **Field-only labels** use the field alone. The hybrid engine also scores
  seniority, location and job type, so realistic labels may favour it.
  Field-only labels remove that advantage and act as a robustness check.

## Reviewing the labels by hand

The rules are a starting point. To correct a grade you disagree with, add a
row to [`label_overrides.csv`](label_overrides.csv):

```
candidate,job_title,grade,note
graduate-python,Finance Intern — Technology,1,a tech internship suits a CS graduate
```

Then run the command again. Overrides are counted in `results.md` and marked
in `labels.csv`.

## Limitations

- The candidates and jobs are fictional, and the labels come from rules
  written by the developer, not from real candidates or recruiters.
- 24 candidates is a small sample, which is why the confidence intervals are
  wide.
- Several rules use the same kinds of information as the engine; the
  field-only labels are there to show how much that matters.
- The timing figure excludes database and network time.

## Files

| File | Contents |
|---|---|
| `results.md` | All result tables and worked examples |
| `results.json` | Every number, for further analysis |
| `per_candidate.csv` | Each candidate's metrics for each method |
| `labels.csv` | Every pair's grade and the reasons for it |
| `label_overrides.csv` | Your hand corrections (empty to start) |
| `chart_methods_ndcg.png` | nDCG@10 by method, with confidence intervals |
| `chart_text_weight.png` | nDCG@10 as the text weight changes |
