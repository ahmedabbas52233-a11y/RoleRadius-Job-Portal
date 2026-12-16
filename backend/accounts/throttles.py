from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class LoginRateThrottle(AnonRateThrottle):
    """5 login attempts per minute per IP."""
    scope = 'login'


class PasswordResetRateThrottle(AnonRateThrottle):
    """3 password reset requests per minute per IP."""
    scope = 'password_reset'


class RegisterRateThrottle(AnonRateThrottle):
    """10 registration attempts per hour per IP."""
    scope = 'register'


class PasswordResetConfirmRateThrottle(AnonRateThrottle):
    """Limits guesses at reset links: 10 attempts per minute per IP."""
    scope = 'password_reset_confirm'


class JoinCompanyRateThrottle(UserRateThrottle):
    """10 join-code attempts per hour per recruiter, so codes can't be brute-forced."""
    scope = 'join_company'
