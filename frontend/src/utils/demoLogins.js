// Demo accounts shown on the sign-in page.
//
// These accounts only exist when the demo data is loaded
// (`python manage.py seed_jobs`, or SEED_DEMO_DATA in Docker).
// Build the frontend with VITE_SHOW_DEMO_LOGINS=false to leave the panel,
// and these details, out of a public deployment (see pages/Login.jsx).

export const DEMO_PASSWORD = 'demo1234'

export const DEMO_ACCOUNTS = [
  { email: 'priya.sharma@email.com', role: 'Candidate' },
  { email: 'hr@techcorp.com', role: 'Recruiter' },
]
