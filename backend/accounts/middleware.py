"""
Security audit middleware — logs auth events, permission denials,
and suspicious requests to a dedicated security log.
"""
import logging
import time

security_log = logging.getLogger('security')


class SecurityAuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = int((time.monotonic() - start) * 1000)

        # Log auth events
        if request.path.startswith('/api/auth/') and request.method == 'POST' and 'login' in request.path:
            if response.status_code == 200:
                security_log.info(
                    'LOGIN_SUCCESS ip=%s user=%s duration=%dms',
                    self._get_ip(request),
                    getattr(getattr(request, 'user', None), 'email', 'anonymous'),
                    duration_ms,
                )
            elif response.status_code in (400, 401, 429):
                security_log.warning(
                    'LOGIN_FAILURE ip=%s status=%d duration=%dms',
                    self._get_ip(request),
                    response.status_code,
                    duration_ms,
                )

        # Log 403 permission denials
        if response.status_code == 403:
            security_log.warning(
                'PERMISSION_DENIED ip=%s method=%s path=%s user=%s',
                self._get_ip(request),
                request.method,
                request.path,
                getattr(getattr(request, 'user', None), 'email', 'anonymous'),
            )

        return response

    @staticmethod
    def _get_ip(request):
        # Same rule as DRF's throttling: only trust X-Forwarded-For when
        # settings.NUM_PROXIES says a proxy is there, and take the address
        # that proxy appended (the first entry can be forged by the client).
        from django.conf import settings
        num_proxies = getattr(settings, 'NUM_PROXIES', 0)
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if num_proxies and x_forwarded:
            addrs = [a.strip() for a in x_forwarded.split(',') if a.strip()]
            if addrs:
                return addrs[-min(num_proxies, len(addrs))]
        return request.META.get('REMOTE_ADDR', 'unknown')
