import contextlib
import logging
from typing import Any, cast

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.db import models
from django.middleware.csrf import get_token, rotate_token
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import (
    CharFilter,
    DjangoFilterBackend,
    FilterSet,
    NumberFilter,
)
from rest_framework import filters as drf_filters
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from applications.models import Application
from jobs.models import Job

from .models import (
    CandidateProfile,
    Company,
    PasswordResetToken,
    RecruiterProfile,
    User,
)
from .permissions import IsRecruiter
from .serializers import (
    CandidateProfileSerializer,
    CandidateProfileUpdateSerializer,
    CandidateSearchResultSerializer,
    ChangePasswordSerializer,
    CompanyCreateSerializer,
    CompanyJoinSerializer,
    CompanySerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RecruiterProfileSerializer,
    RecruiterProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
    check_password_strength,
)
from .throttles import (
    JoinCompanyRateThrottle,
    LoginRateThrottle,
    PasswordResetConfirmRateThrottle,
    PasswordResetRateThrottle,
    RegisterRateThrottle,
)
from .utils import (
    clear_cookie_response,
    extract_text_from_cv,
    make_cookie_response,
    send_verification_email,
)

logger = logging.getLogger('roleradius')


def _validated(serializer) -> dict[str, Any]:
    """validated_data as a plain dict (call only after is_valid()).

    The DRF type stubs declare validated_data as possibly empty, which makes
    the type checker flag every subscript even though is_valid() has run.
    """
    return cast(dict[str, Any], serializer.validated_data)


def _revoke_refresh_tokens(user) -> None:
    """Blacklist every refresh token issued to `user`, signing them out everywhere.

    Used after a password change or reset, so a stolen session can't outlive
    the password it was obtained with.
    """
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


def axes_lockout_response(request, credentials, *args, **kwargs):
    """Called by django-axes when an account is locked out."""
    from rest_framework.response import Response
    return Response(
        {'detail': 'Account temporarily locked after too many failed attempts. Try again in 30 minutes.'},
        status=status.HTTP_429_TOO_MANY_REQUESTS
    )


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegisterRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Send verification email (non-blocking)
        send_verification_email(user)

        refresh = RefreshToken.for_user(user)
        rotate_token(request)   # new CSRF token for the new session
        response = Response({
            'user': UserSerializer(user).data,
            'detail': 'Account created. Please verify your email.'
        }, status=status.HTTP_201_CREATED)
        return make_cookie_response(response, refresh)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = _validated(serializer)['user']
        refresh = RefreshToken.for_user(user)
        rotate_token(request)   # new CSRF token for the new session
        response = Response({'user': UserSerializer(user).data})
        return make_cookie_response(response, refresh)


class LogoutView(APIView):
    """Blacklist the refresh token and clear both cookies.

    Open to everyone so that signing out still works after the 15-minute
    access token has expired. Holding the refresh token is what lets a
    caller revoke it, and SameSite=Lax stops other sites sending the cookie
    with a cross-site POST.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        refresh_token = request.COOKIES.get(settings.JWT_COOKIE_REFRESH_NAME) or request.data.get('refresh')
        # An expired or already-blacklisted token is fine on logout.
        if refresh_token:
            with contextlib.suppress(TokenError):
                RefreshToken(refresh_token).blacklist()
        response = Response({'detail': 'Logged out successfully.'})
        return clear_cookie_response(response)


class TokenRefreshCookieView(APIView):
    """Swap the refresh cookie for a new access token and a new refresh token.

    Rotation: the refresh token that was used is blacklisted and a new one
    is issued (ROTATE_REFRESH_TOKENS and BLACKLIST_AFTER_ROTATION in
    settings). A stolen refresh token then works at most once, and using it
    signs the real user out, which makes the theft visible.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        invalid = Response({'detail': 'Invalid or expired refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        refresh_token = request.COOKIES.get(settings.JWT_COOKIE_REFRESH_NAME)
        if not refresh_token:
            return Response({'detail': 'No refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            refresh = RefreshToken(refresh_token)   # checks signature, expiry and the blacklist
        except TokenError:
            return invalid

        user = User.objects.filter(pk=refresh.payload.get(jwt_settings.USER_ID_CLAIM), is_active=True).first()
        if user is None:
            return invalid

        if jwt_settings.ROTATE_REFRESH_TOKENS:
            if jwt_settings.BLACKLIST_AFTER_ROTATION:
                refresh.blacklist()
            refresh = RefreshToken.for_user(user)

        return make_cookie_response(Response({'detail': 'Token refreshed.'}), refresh)


class VerifyEmailView(APIView):
    """Activate a user's email from the signed verification link."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, token):
        try:
            data = signing.loads(token, salt='email-verify', max_age=86400)  # 24 hours
            user = User.objects.get(id=data['user_id'])
            if user.is_email_verified:
                return Response({'detail': 'Email already verified.'})
            user.is_email_verified = True
            user.save(update_fields=['is_email_verified'])
            logger.info('Email verified for %s', user.email)
            return Response({'detail': 'Email verified successfully. You can now use all features.'})
        except signing.SignatureExpired:
            return Response({'detail': 'Verification link has expired. Request a new one.'}, status=400)
        except (signing.BadSignature, User.DoesNotExist):
            return Response({'detail': 'Invalid verification link.'}, status=400)


class ResendVerificationEmailView(APIView):
    """Re-send the verification email for the logged-in user."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.is_email_verified:
            return Response({'detail': 'Email is already verified.'})
        send_verification_email(request.user)
        return Response({'detail': 'Verification email sent.'})


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        # The app calls this on every page load, so it is where a returning
        # user's browser gets its csrftoken cookie if it doesn't have one.
        get_token(request)
        return super().retrieve(request, *args, **kwargs)


class CandidateProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CandidateProfileUpdateSerializer
        return CandidateProfileSerializer

    def get_object(self):
        return get_object_or_404(CandidateProfile, user=self.request.user)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CandidateProfileSerializer(instance).data)


class CVUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if request.user.role != User.CANDIDATE:
            return Response({'detail': 'Only candidates can upload CVs.'}, status=403)
        cv_file = request.FILES.get('cv')
        if not cv_file:
            return Response({'detail': 'No file provided.'}, status=400)

        # Extension check
        allowed_exts = ['.pdf', '.docx', '.txt']
        name_lower = cv_file.name.lower()
        if not any(name_lower.endswith(ext) for ext in allowed_exts):
            return Response({'detail': 'Only PDF, DOCX, and TXT files are allowed.'}, status=400)

        # Size check
        if cv_file.size > 5 * 1024 * 1024:
            return Response({'detail': 'File size cannot exceed 5 MB.'}, status=400)

        # MIME type verification via magic bytes (python-magic)
        try:
            import magic
            cv_file.seek(0)
            header = cv_file.read(2048)
            cv_file.seek(0)
            mime = magic.from_buffer(header, mime=True)
            ext = '.' + name_lower.rsplit('.', 1)[-1]
            allowed_by_ext = {
                '.pdf': {'application/pdf'},
                '.docx': {
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    'application/zip',  # libmagic may report a DOCX as a plain zip container
                },
                '.txt': {'text/plain'},
            }
            if mime not in allowed_by_ext[ext]:
                return Response({'detail': 'File content does not match its extension.'}, status=400)
        except ImportError:
            # python-magic (or libmagic on Windows) not installed: fall back to
            # the extension check above.
            logger.info('python-magic unavailable; CV content type not checked')
        except Exception:
            # If the check itself breaks, refuse the file rather than let an
            # unchecked upload through.
            logger.warning('CV content-type check failed', exc_info=True)
            return Response({'detail': 'Could not check this file. Please try another copy.'}, status=400)

        profile = request.user.candidate_profile
        old_cv = profile.cv.name if profile.cv else None
        profile.cv = cv_file
        profile.cv_text = extract_text_from_cv(cv_file)
        profile.save()
        # Remove the previous file so replaced CVs (personal data) don't pile up in storage
        if old_cv and old_cv != profile.cv.name:
            try:
                profile.cv.storage.delete(old_cv)
            except Exception:
                logger.warning('Could not delete old CV %s', old_cv, exc_info=True)
        cv_url = None
        try:
            cv_url = profile.cv.url
        except (ValueError, OSError):
            # Storage backend could not build a URL; the file is still saved.
            logger.warning('Could not build CV URL for user %s', request.user.id, exc_info=True)
        return Response({'cv_url': cv_url, 'detail': 'CV uploaded and indexed for AI matching.'})


class RecruiterProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return RecruiterProfileUpdateSerializer
        return RecruiterProfileSerializer

    def get_object(self):
        return get_object_or_404(RecruiterProfile, user=self.request.user)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(RecruiterProfileSerializer(instance).data)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'user': request.user})
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(_validated(serializer)['old_password']):
            return Response({'old_password': 'Incorrect password.'}, status=400)
        request.user.set_password(_validated(serializer)['new_password'])
        request.user.save()
        # Sign out every other device, then give this browser fresh tokens
        # so the person who just changed the password stays logged in.
        _revoke_refresh_tokens(request.user)
        response = Response({'detail': 'Password changed successfully. Other devices have been signed out.'})
        return make_cookie_response(response, RefreshToken.for_user(request.user))


class DeleteAccountView(APIView):
    """
    Self-service account deletion (GDPR "right to erasure").

    Requires the current password as confirmation — this is a destructive,
    irreversible action. Deleting a User cascades (see models.py
    on_delete=CASCADE) to their CandidateProfile/RecruiterProfile and every
    Application tied to them. For a recruiter this also deletes every Job
    they posted (and, transitively, all applications to those jobs) — the
    frontend must warn about this consequence before calling this endpoint.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        password = request.data.get('password', '')
        if not password or not request.user.check_password(password):
            return Response({'password': 'Incorrect password.'}, status=400)

        user = request.user
        email = user.email
        with contextlib.suppress(TokenError):
            refresh_token = request.COOKIES.get(settings.JWT_COOKIE_REFRESH_NAME)
            if refresh_token:
                RefreshToken(refresh_token).blacklist()

        user.delete()
        logger = logging.getLogger('roleradius')
        logger.info('Account deleted: %s', email)

        response = Response({'detail': 'Your account and all associated data have been deleted.'})
        return clear_cookie_response(response)


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetRateThrottle]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = User.objects.get(email=_validated(serializer)['email'])
            token_obj = PasswordResetToken.objects.create(user=user)
            reset_url = f"{settings.FRONTEND_URL}/reset-password/{token_obj.token}"
            send_mail(
                'RoleRadius – Reset Your Password',
                f'Hi {user.full_name},\n\nReset your password: {reset_url}\n\nThis link expires in 2 hours.',
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=True,
            )
        except User.DoesNotExist:
            pass
        return Response({'detail': 'If that email exists, a reset link has been sent.'})


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetConfirmRateThrottle]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token_obj = PasswordResetToken.objects.get(token=_validated(serializer)['token'])
        except PasswordResetToken.DoesNotExist:
            return Response({'detail': 'Invalid reset token.'}, status=400)
        if not token_obj.is_valid():
            return Response({'detail': 'This reset link has expired or already been used.'}, status=400)
        user = token_obj.user
        check_password_strength(_validated(serializer)['new_password'], user)
        user.set_password(_validated(serializer)['new_password'])
        user.save()
        # This link and any other unused reset links for the account stop
        # working, and every existing session is signed out.
        PasswordResetToken.objects.filter(user=user, used=False).update(used=True)
        _revoke_refresh_tokens(user)
        return Response({'detail': 'Password reset successfully. Please log in with your new password.'})


class PublicCandidateProfileView(generics.RetrieveAPIView):
    """
    Recruiter-only candidate profile lookup.

    SECURITY: this previously allowed any authenticated user (candidates
    included) to fetch any other candidate's full profile — email, phone,
    desired salary, education, experience — by guessing/discovering a UUID.
    Only recruiters have a legitimate need to look up a candidate by ID
    (e.g. from a matched-candidates or applicant list), so this is now
    scoped to IsRecruiter, and further restricted to candidates who are
    actually open_to_work (a recruiter has no legitimate need to view the
    profile of someone who has turned visibility off, unless that person
    has applied to one of their jobs — see has_object_permission below).
    """
    serializer_class = CandidateProfileSerializer
    permission_classes = [IsRecruiter]
    lookup_field = 'user__id'
    lookup_url_kwarg = 'user_id'

    def get_queryset(self):
        return CandidateProfile.objects.select_related('user')

    def get_object(self):
        profile = super().get_object()
        # Allow the lookup if the candidate is open to work, OR if they have
        # applied to one of this recruiter's jobs (so a recruiter can always
        # review an applicant, even after that applicant flips open_to_work
        # off post-application).
        if profile.open_to_work:
            return profile
        # Any job this recruiter can manage counts, including teammates' jobs,
        # so a team can review every applicant to the team's roles.
        has_applied = Application.objects.filter(
            candidate=profile.user, job__in=Job.objects.manageable_by(self.request.user)
        ).exists()
        if not has_applied:
            from django.http import Http404
            raise Http404('Candidate profile not found.')
        return profile


class PublicRecruiterProfileView(generics.RetrieveAPIView):
    serializer_class = RecruiterProfileSerializer
    permission_classes = [permissions.AllowAny]
    queryset = RecruiterProfile.objects.all()
    lookup_field = 'user__id'
    lookup_url_kwarg = 'user_id'


class CandidateSearchFilter(FilterSet):
    location = CharFilter(field_name='location', lookup_expr='icontains')
    min_experience_years = NumberFilter(field_name='experience_years', lookup_expr='gte')
    max_experience_years = NumberFilter(field_name='experience_years', lookup_expr='lte')

    class Meta:
        model = CandidateProfile
        fields = ['location', 'min_experience_years', 'max_experience_years']


class CandidateSearchView(generics.ListAPIView):
    """
    Recruiter-only talent search: browse/search the pool of open-to-work
    candidates directly, rather than only ever seeing whoever happened to
    apply. This is the "sourcing" half of recruiting that a pure
    inbound-applicants pipeline can't do.

    `skills` accepts a comma-separated list and matches candidates who
    have ANY of the given skills (case-insensitive), e.g.
    ?skills=Python,Django
    """
    serializer_class = CandidateSearchResultSerializer
    permission_classes = [IsRecruiter]
    filter_backends = [DjangoFilterBackend, drf_filters.SearchFilter, drf_filters.OrderingFilter]  # pyright: ignore[reportAssignmentType]  # django-filter's backend does not match DRF's stub protocol
    filterset_class = CandidateSearchFilter
    search_fields = ['headline', 'bio', 'location']
    ordering_fields = ['experience_years', 'created_at']
    ordering = ['-updated_at']

    def get_queryset(self):
        qs = CandidateProfile.objects.filter(open_to_work=True).select_related('user')
        skills_param = self.request.query_params.get('skills')
        if skills_param:
            wanted = [s.strip().lower() for s in skills_param.split(',') if s.strip()]
            if wanted:
                q = models.Q()
                for skill in wanted:
                    q |= models.Q(skills__icontains=skill)
                qs = qs.filter(q)
        return qs


class MyCompanyView(APIView):
    """
    GET the requesting recruiter's own Company (with join_code and teammate
    roster) if they belong to one. A solo recruiter gets 204 No Content, so
    the frontend shows the create/join prompt without a console error.
    """
    permission_classes = [IsRecruiter]

    def get(self, request):
        profile = request.user.recruiter_profile
        if profile.company is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        data = dict(CompanySerializer(profile.company).data)
        data['my_role'] = profile.company_role
        data['can_manage_jobs'] = profile.can_manage_jobs
        data['can_manage_teammates'] = profile.can_manage_teammates
        return Response(data)


class CreateCompanyView(APIView):
    """Create a new Company and join it immediately as its first member."""
    permission_classes = [IsRecruiter]

    def post(self, request):
        profile = request.user.recruiter_profile
        if profile.company is not None:
            return Response(
                {'detail': 'You are already part of a company. Leave it first to create a new one.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer = CompanyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = serializer.save(created_by=request.user)
        profile.company = company
        profile.company_role = RecruiterProfile.OWNER
        profile.save(update_fields=['company', 'company_role'])
        return Response(CompanySerializer(company).data, status=status.HTTP_201_CREATED)


class JoinCompanyView(APIView):
    """Join an existing Company using its join_code."""
    permission_classes = [IsRecruiter]
    throttle_classes = [JoinCompanyRateThrottle]

    def post(self, request):
        profile = request.user.recruiter_profile
        if profile.company is not None:
            return Response(
                {'detail': 'You are already part of a company. Leave it first to join another.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer = CompanyJoinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        join_code = _validated(serializer)['join_code']
        try:
            company = Company.objects.get(join_code=join_code)
        except Company.DoesNotExist:
            return Response({'join_code': 'No company found with that code.'}, status=status.HTTP_404_NOT_FOUND)
        profile.company = company
        profile.company_role = RecruiterProfile.MEMBER
        profile.save(update_fields=['company', 'company_role'])
        return Response(CompanySerializer(company).data)


class LeaveCompanyView(APIView):
    """
    Leave the requesting recruiter's current Company, reverting them to a
    solo recruiter (their own jobs stay theirs; they simply lose
    visibility into former teammates' jobs, and vice versa). The Company
    record itself is left intact even if this empties it -- no cascading
    delete-on-empty, since a small orphaned Company row is harmless and
    reversible (someone could still join it again later via its code),
    whereas auto-deleting it would be a surprising, hard-to-reverse side
    effect for whoever still has the join_code.
    """
    permission_classes = [IsRecruiter]

    def post(self, request):
        profile = request.user.recruiter_profile
        if profile.company is None:
            return Response({'detail': 'You are not part of a company.'}, status=status.HTTP_400_BAD_REQUEST)
        profile.company = None
        profile.company_role = ''
        profile.save(update_fields=['company', 'company_role'])
        return Response({'detail': 'You have left the company.'})


class RemoveTeammateView(APIView):
    """
    Remove a teammate from the company (owner/admin only). Resolves the gap
    where the only way off a team was voluntary -- a bad-actor teammate
    could not otherwise be cut off. The owner cannot be removed by anyone
    (they'd need to leave voluntarily, which is intentional -- ownership
    transfer isn't implemented, so removing the owner would orphan the
    company's management).
    """
    permission_classes = [IsRecruiter]

    def post(self, request, user_id):
        profile = request.user.recruiter_profile
        if not profile.can_manage_teammates:
            return Response(
                {'detail': 'Only an owner or admin can remove teammates.'},
                status=status.HTTP_403_FORBIDDEN
            )
        target = get_object_or_404(
            RecruiterProfile, user_id=user_id, company=profile.company
        )
        if target.user_id == request.user.id:
            return Response({'detail': 'Use the leave-company endpoint to remove yourself.'}, status=status.HTTP_400_BAD_REQUEST)
        if target.company_role == RecruiterProfile.OWNER:
            return Response({'detail': 'The owner cannot be removed.'}, status=status.HTTP_400_BAD_REQUEST)
        if target.company_role == RecruiterProfile.ADMIN and profile.company_role != RecruiterProfile.OWNER:
            return Response({'detail': 'Only the owner can remove an admin.'}, status=status.HTTP_403_FORBIDDEN)
        target.company = None
        target.company_role = ''
        target.save(update_fields=['company', 'company_role'])
        return Response({'detail': f'{target.user.full_name} has been removed from the company.'})


class UpdateTeammateRoleView(APIView):
    """
    Change a teammate's role (owner only). Lets an owner promote a member
    to admin, demote an admin back to member, or set/unset viewer
    (read-only) access -- the granularity that was missing entirely
    before this: every teammate previously had identical, all-or-nothing
    access.
    """
    permission_classes = [IsRecruiter]

    def patch(self, request, user_id):
        profile = request.user.recruiter_profile
        if profile.company is None or profile.company_role != RecruiterProfile.OWNER:
            return Response(
                {'detail': 'Only the company owner can change teammate roles.'},
                status=status.HTTP_403_FORBIDDEN
            )
        new_role = request.data.get('role')
        valid_roles = {RecruiterProfile.ADMIN, RecruiterProfile.MEMBER, RecruiterProfile.VIEWER}
        if new_role not in valid_roles:
            return Response(
                {'detail': f'Invalid role. Choose from: {sorted(valid_roles)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        target = get_object_or_404(
            RecruiterProfile, user_id=user_id, company=profile.company
        )
        if target.user_id == request.user.id:
            return Response({'detail': 'The owner cannot change their own role.'}, status=status.HTTP_400_BAD_REQUEST)
        target.company_role = new_role
        target.save(update_fields=['company_role'])
        return Response({'detail': f'{target.user.full_name} is now {new_role}.'})
