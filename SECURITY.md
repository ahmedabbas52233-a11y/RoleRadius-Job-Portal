# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 1.5.x   | :white_check_mark: |
| < 1.5   | :x:                |

## Reporting a Vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Email: **Ahmedabbas52233@gmail.com**

Include in your report:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (optional)

You will receive a response within **48 hours**. If the issue is confirmed,
a patch will be released within 7 days and you will be credited in the
CHANGELOG unless you prefer to remain anonymous.

## Security Features Implemented

| Feature | Implementation |
|---------|---------------|
| Authentication | JWT in httpOnly cookies, not localStorage. Access token 15 minutes, refresh token 7 days. |
| Refresh token rotation | Each refresh token works once: using it blacklists it and issues a new one. A deactivated account cannot refresh. |
| Sign-out | Blacklists the refresh token on the server and clears both cookies, even after the access token has expired. The refresh cookie is sent only to `/api/auth/`. |
| Session revocation | Changing or resetting the password blacklists every refresh token the user holds (the current session gets a new one after a change). |
| CSRF protection | `SameSite=Lax` cookies, plus Django's CSRF check on every POST, PUT, PATCH and DELETE authenticated by the cookie (`X-CSRFToken` must match the `csrftoken` cookie). The CSRF token is replaced at sign-in and sign-up. Bearer-token clients (Swagger, scripts) are not cookie-based and need no CSRF token. |
| Account lockout | django-axes: 5 failed attempts for the same email and IP lock that pair for 30 minutes. |
| Rate limiting | Login 5/min, password reset 3/min, reset confirm 10/min, registration 10/hour, joining a company 10/hour. |
| Password validation | Django validators (length, similarity, common passwords, numeric) on sign-up, change and reset. |
| Role and field locks | Role and email cannot be changed through the profile API; every endpoint checks role and team membership on the server. |
| File upload safety | Extension allow-list (.pdf, .docx, .txt), 5 MB limit, content checked against the extension, 20-page and 50,000-character limits on extracted text. |
| SQL injection | Django ORM; no raw queries. |
| XSS | React escapes output; no `dangerouslySetInnerHTML`; Content Security Policy via django-csp (no `unsafe-inline` scripts in production). |
| Production headers | HTTPS redirect, HSTS (1 year, preload), `X-Frame-Options: DENY`, `nosniff`, strict referrer policy. |
| Open redirects | Post-login redirects are limited to paths on this site. |
| Secrets | Credentials in `.env`, which is never committed; the app refuses to start in production with the placeholder `SECRET_KEY`. |
| Email verification | Signed tokens (django.core.signing), valid for 24 hours. |
| Password reset | Single-use UUID tokens valid for 2 hours; a reset marks every unused token as used. |

## Known Accepted Risks

- **Synchronous ML matching.** The TF-IDF engine runs in the request
  thread. A slow match on a very large dataset could delay a response but
  cannot be exploited for code execution.
- **Refresh in two tabs at the same moment.** If two tabs refresh within
  the same instant, the second may use a token the first just rotated, and
  that tab is signed out. The shared cookie makes this rare.
- **CV files on Cloudinary** (when configured) are stored at unlisted URLs
  rather than behind authentication.
