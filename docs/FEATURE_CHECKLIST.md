# RoleRadius: features and the evidence for each

Checked on 23 December 2026 from the 1.5.1 package, unzipped into an empty
folder and set up by following `HOW_TO_RUN.md`: Python 3.12, a fresh
virtual environment, Django 5.2.20 and an empty PostgreSQL 16 database.
For 1.5.2 (25 December 2026) the backend and frontend tests, Ruff and the
production build were run again; the other checks did not need repeating
because 1.5.2 changes only account deletion.

| Check | Result |
|---|---|
| Backend tests (`python manage.py test`) | 271 passed |
| Frontend unit tests (`npm test`) | 25 passed |
| Live API checks against a running server | 112 of 112 passed |
| ESLint, Ruff, Pyright (type checking) | No problems |
| Production build (`npm run build`) | Builds |
| `makemigrations --check` | No missing migrations |
| Dependency security audits (pip-audit, npm audit) | No known vulnerabilities |
| Browser tests: every page as visitor, candidate and recruiter | No errors |
| Accessibility (axe, WCAG 2.2 AA) at 7 screen widths, 320 to 1920 px | No problems |
| Lighthouse (production build) | 100 in every category on desktop; 97 to 100 in the phone test |

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| 1 | Registration for candidates and recruiters, validation, duplicate-email rejection, password strength rules | Done | `RegisterTests`, `PasswordStrengthTests`, browser sign-up test |
| 2 | Secure login: JWT in httpOnly cookies, single-use refresh tokens, sign-out that revokes the session, CSRF check, per-account lockout after repeated failures | Done | `LoginTests`, `AuthLifecycleTests`, `LockoutTests`, `RefreshRotationAndLogoutTests`, `CookieCsrfTests`, browser sign-in test |
| 3 | Password reset, change password, email verification; sign-out of other sessions after a password change | Done | `PasswordResetTests`, `SessionRevocationTests`, browser reset test |
| 4 | Candidate profile: skills, experience, desired job types and salary range, visibility to recruiters | Done | `CandidateProfileTests`, `CandidateVisibilityTests` |
| 5 | CV upload (PDF, DOCX, TXT), 5 MB limit, file-content check, text extraction for matching | Done | `CVUploadValidationTests`, `CVUploadTests` |
| 6 | Recruiter profile and company | Done | `CompanyTests`, API checks |
| 7 | Job posting, editing, pausing, deleting; search and filters | Done | `JobCreateTests`, `JobUpdateDeleteTests`, `JobListTests`, `JobDetailVisibilityTests` |
| 8 | Saved jobs | Done | `SaveJobTests` |
| 9 | Hybrid AI matching (TF-IDF cosine similarity plus skills with synonyms, location, experience, job type and salary) with a per-factor explanation | Done | `ComputeMatchScoreTests`, `EndToEndHybridMatchTests`, `WeightsTests` and others in `matching/tests.py` |
| 10 | The same candidate and job get the same score on every screen | Done | `ScoreConsistencyTests` |
| 11 | Applications with a cover letter, duplicate-apply guard, withdraw or decline an offer | Done | `ApplyToJobTests`, `WithdrawApplicationTests` |
| 12 | Recruiter pipeline with an enforced status state machine and history timeline | Done | `StatusTransitionGuardTests`, `RecruiterUpdateStatusTests` |
| 13 | Bulk status updates | Done | `BulkUpdateApplicationStatusTests` |
| 14 | Interview rounds with a private scorecard (hidden from candidates), scores limited to 1 to 5 | Done | `InterviewRoundTests`, `InterviewScoreValidationTests` |
| 15 | Teams: join code, owner, admin, member and viewer roles, shared access to jobs and applicants | Done | `CompanyRoleTests`, `ManageableJobsAccessTests`, `TeammateApplicantAccessTests` |
| 16 | Talent search for recruiters, respecting candidate visibility and protecting personal data | Done | `CandidateSearchTests`, `PublicCandidateProfileSecurityTests` |
| 17 | Job alerts: open-to-work candidates who match a new job (40% or more) are emailed | Done | `JobAlertTests` |
| 18 | Account deletion, including the uploaded CV file | Done | `DeleteAccountTests`, `DeleteAccountRemovesCVTests` |
| 19 | API documentation (Swagger and OpenAPI) | Done | `/api/schema/swagger-ui/`, API checks |
| 20 | Security: CSP, CORS, rate limiting, account fields locked against role changes, safe redirects after login, proxy-aware IP handling | Done | `AccountFieldLockTests`, `ClientIpTests`, frontend `safeRedirect` tests |
| 21 | Responsive, accessible React interface | Done | Browser and accessibility tests above |
| 22 | Offline evaluation of the matching against simpler methods | Done | `python manage.py evaluate_matching`, `docs/evaluation/results.md`, `EvaluationRunTests` and others in `matching/tests_evaluation.py` |

## Known limitations

- Emails (verification, password reset) are printed in the backend terminal. Sending through a real mail server is supported by the settings but has not been tested.
- The application has not been deployed to a public server. The full Docker stack (`docker compose up --build`) was built and run on a Windows laptop with Docker Desktop on 22 December 2026, signing in as both a candidate and a recruiter.
- Match scores are a heuristic. They were evaluated offline against rule-based labels for fictional candidates (`docs/evaluation/`), not against hiring outcomes or real people's judgements.
- When Cloudinary is used for uploads, CV links are public to anyone who has the link.
