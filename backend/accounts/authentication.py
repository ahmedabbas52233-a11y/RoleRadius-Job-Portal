"""
Custom JWT authentication that reads tokens from httpOnly cookies.

Why cookies instead of localStorage:
  - httpOnly cookies cannot be read by JavaScript → XSS attacks can't steal tokens
  - Cookies are sent automatically → no manual Authorization header management
  - SameSite=Lax prevents CSRF on modern browsers

Because cookies are sent automatically, a request authenticated by the
cookie must also pass Django's CSRF check on POST, PUT, PATCH and DELETE
(the X-CSRFToken header must match the csrftoken cookie). This is the same
check DRF's SessionAuthentication applies, and it is a second layer behind
SameSite=Lax.

Falls back to Authorization header so the Swagger UI and API clients still work.
A bearer token is never sent automatically, so those requests need no CSRF check.
"""
from django.conf import settings
from rest_framework import exceptions
from rest_framework.authentication import CSRFCheck
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError


class CookieJWTAuthentication(JWTAuthentication):
    """
    Attempt cookie authentication first, then fall back to the standard
    Authorization: Bearer <token> header for API clients and Swagger UI.
    """

    def authenticate(self, request):
        access_token = request.COOKIES.get(
            getattr(settings, 'JWT_COOKIE_ACCESS_NAME', 'access_token')
        )
        if access_token:
            try:
                validated = self.get_validated_token(access_token.encode())
                user = self.get_user(validated)
            except (TokenError, InvalidToken):
                # Token expired or invalid — fall through to header check
                # The frontend's refresh interceptor will handle the 401
                pass
            else:
                self.enforce_csrf(request)
                return user, validated

        # Fall back to Authorization header (for API clients / Swagger)
        return super().authenticate(request)

    @staticmethod
    def enforce_csrf(request):
        """Reject unsafe requests whose CSRF token is missing or wrong (as DRF's SessionAuthentication does)."""
        def dummy_get_response(request):  # pragma: no cover
            return None

        check = CSRFCheck(dummy_get_response)
        check.process_request(request)   # reads the csrftoken cookie into request.META
        reason = check.process_view(request, None, (), {})
        if reason:
            raise exceptions.PermissionDenied(f'CSRF Failed: {reason}')
