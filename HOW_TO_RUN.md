# How to run RoleRadius from this package

Ahmad Abbas Hussain, final-year Computing project, Arden University.
Source repository: https://github.com/ahmedabbas52233-a11y/RoleRadius-Job-Portal (version 1.5.2)

This package holds the complete source code. It does not include installed
packages (`node_modules`, the Python virtual environment), the build output,
the Git history or any `.env` file with real keys. The steps below recreate
everything those folders contain.

## What you need

- Python 3.12
- Node.js 20 or newer
- PostgreSQL 14 or newer (the project uses PostgreSQL only)

## 1. Create the database

```
psql -U postgres -c "CREATE DATABASE roleradius_db;"
```

## 2. Start the backend (first terminal)

Windows PowerShell:

```
cd RoleRadius\backend
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_jobs
python manage.py runserver
```

On macOS or Linux, use `python3.12 -m venv venv`, `source venv/bin/activate`
and `cp .env.example .env` instead.

`.env.example` works as it is for local use if your PostgreSQL user is
`postgres` with the password `postgres`. Otherwise, edit `DB_USER` and
`DB_PASSWORD` in `.env` before running `migrate`.

## 3. Start the frontend (second terminal)

```
cd RoleRadius/frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Demo accounts

`seed_jobs` creates 79 jobs from 14 companies. Every demo account uses the
password `demo1234`.

| Email | Role |
|---|---|
| `priya.sharma@email.com` | Candidate (data science profile, good for AI matches) |
| `alex.chen@email.com` | Candidate |
| `tom.walker@email.com` | Candidate |
| `hr@techcorp.com` | Recruiter (TechCorp, has applicants to review) |

The sign-in page lists the candidate and recruiter demo accounts; select one
to fill in the form. They only work when the demo data is loaded.

Emails such as verification and password-reset links are printed in the
backend terminal instead of being sent.

## Running the tests

```
cd backend
python manage.py test

cd ../frontend
npm test
```

## Matching evaluation

```
cd backend
python manage.py evaluate_matching
```

This ranks the demo jobs for 24 fictional candidates and compares RoleRadius
with simpler methods. It doesn't change the database. The results and the
method are in `docs/evaluation/`. Add `--charts` to redraw the charts (needs
`pip install matplotlib`).

## Running with Docker instead

If Docker Desktop is installed, run `docker compose up --build` in the
`RoleRadius` folder and open http://localhost. Demo data is loaded
automatically.

## Where to look

- `README.md`: features, how the matching engine works, architecture and security.
- `backend/matching/engine.py`: the matching engine.
- `CHANGELOG.md`: what changed in each version.
- `docs/screenshots/`: screenshots of every main page.
- `docs/FEATURE_CHECKLIST.md`: each promised feature with the tests that cover it.
- `docs/evaluation/`: the matching evaluation, its method and results.
