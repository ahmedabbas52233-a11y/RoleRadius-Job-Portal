from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404
from django_filters import rest_framework as django_filters
from django_filters.rest_framework import (
    BooleanFilter,
    CharFilter,
    ChoiceFilter,
    DjangoFilterBackend,
    FilterSet,
)
from rest_framework import filters, generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import CanManageJobs, IsRecruiter

from .models import Job, SavedJob
from .serializers import (
    JobCreateUpdateSerializer,
    JobDetailSerializer,
    JobListSerializer,
    SavedJobSerializer,
)


class JobFilter(FilterSet):
    title = CharFilter(field_name='title', lookup_expr='icontains')
    location = CharFilter(field_name='location', lookup_expr='icontains')
    company = CharFilter(field_name='company_name', lookup_expr='icontains')
    category = CharFilter(field_name='category', lookup_expr='icontains')
    job_type = ChoiceFilter(choices=Job.JOB_TYPE_CHOICES)
    experience_level = ChoiceFilter(choices=Job.EXPERIENCE_CHOICES)
    work_mode = ChoiceFilter(choices=Job.WORK_MODE_CHOICES)
    salary_min = django_filters.NumberFilter(field_name='salary_min', lookup_expr='gte')
    salary_max = django_filters.NumberFilter(field_name='salary_max', lookup_expr='lte')
    is_active = BooleanFilter(field_name='is_active')

    class Meta:
        model = Job
        fields = ['job_type', 'experience_level', 'work_mode', 'is_active']


def _annotate_jobs(queryset, user):
    """
    Annotate job queryset to avoid N+1 queries.

    - application_count: annotated via SQL COUNT, zero extra queries
    - saved_ids / applied_ids: fetched once per request and passed via context

    IMPORTANT: Django silently clears a model's Meta.ordering whenever you
    call .annotate() with an aggregate function (documented ORM behavior --
    aggregation can change what "default order" even means), so the
    -created_at ordering Job.Meta declares is lost the moment this runs
    unless it's explicitly reapplied here. Without this, paginated job
    listings become non-deterministically ordered per page (surfaced as
    DRF's UnorderedObjectListWarning during testing) -- a real, pre-existing
    gap, not a cosmetic one: a caller paging through /jobs/ could see the
    same job twice or skip one entirely across page boundaries.
    """
    return queryset.annotate(
        application_count_annotated=Count('applications', distinct=True)
    ).select_related('recruiter__recruiter_profile').order_by('-created_at')


class JobListView(generics.ListAPIView):
    serializer_class = JobListSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]  # pyright: ignore[reportAssignmentType]  # django-filter's backend does not match DRF's stub protocol
    filterset_class = JobFilter
    search_fields = ['title', 'company_name', 'description', 'skills_required', 'location', 'category']
    ordering_fields = ['created_at', 'salary_min', 'views_count']
    ordering = ['-created_at']

    def get_queryset(self):
        return _annotate_jobs(
            Job.objects.filter(is_active=True),
            self.request.user
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        if self.request.user.is_authenticated and self.request.user.role == User.CANDIDATE:
            ctx['saved_ids'] = set(
                SavedJob.objects.filter(candidate=self.request.user)
                .values_list('job_id', flat=True)
            )
            ctx['applied_ids'] = set(
                self.request.user.applications.values_list('job_id', flat=True)
            )
        return ctx


class JobDetailView(generics.RetrieveAPIView):
    serializer_class = JobDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        # Deleted jobs are gone for everyone. A paused job is still visible to
        # the recruiters who manage it and to candidates who applied to it
        # (their dashboard links here); everyone else gets a 404.
        user = self.request.user
        visible = Q(is_active=True)
        if user.is_authenticated:
            if user.role == User.RECRUITER:
                visible |= Q(pk__in=Job.objects.manageable_by(user).values('pk'))
            elif user.role == User.CANDIDATE:
                visible |= Q(applications__candidate=user)
        return (
            Job.objects.filter(visible, deleted_at__isnull=True)
            .select_related('recruiter__recruiter_profile')
            .distinct()
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        if self.request.user.is_authenticated and self.request.user.role == User.CANDIDATE:
            job_id = self.kwargs.get('pk')
            ctx['saved_ids'] = set(
                SavedJob.objects.filter(candidate=self.request.user, job_id=job_id)
                .values_list('job_id', flat=True)
            )
            ctx['applied_ids'] = set(
                self.request.user.applications.filter(job_id=job_id)
                .values_list('job_id', flat=True)
            )
        return ctx

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # Count views of live jobs by anyone other than the job's own team.
        # F() makes the database do the +1, so simultaneous views aren't lost.
        own_team = (
            request.user.is_authenticated and request.user.role == User.RECRUITER
            and Job.objects.manageable_by(request.user).filter(pk=instance.pk).exists()
        )
        if instance.is_active and not own_team:
            Job.objects.filter(pk=instance.pk).update(views_count=F('views_count') + 1)
            instance.refresh_from_db(fields=['views_count'])
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class RecruiterJobListView(generics.ListAPIView):
    serializer_class = JobListSerializer
    permission_classes = [IsRecruiter]

    def get_queryset(self):
        return _annotate_jobs(
            Job.objects.manageable_by(self.request.user),
            self.request.user
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx


class JobCreateView(generics.CreateAPIView):
    serializer_class = JobCreateUpdateSerializer
    permission_classes = [IsRecruiter, CanManageJobs]

    def perform_create(self, serializer):
        recruiter_profile = self.request.user.recruiter_profile
        serializer.save(
            recruiter=self.request.user,
            company_name=recruiter_profile.company_name,
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            JobDetailSerializer(serializer.instance, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )


class JobUpdateView(generics.UpdateAPIView):
    serializer_class = JobCreateUpdateSerializer
    permission_classes = [IsRecruiter, CanManageJobs]

    def get_queryset(self):
        return Job.objects.manageable_by(self.request.user)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        # The job's text/requirements may have changed materially enough to
        # shift match scores — re-score every existing application rather
        # than leave them frozen at whatever they were when first applied.
        # (This was previously a documented-but-dead code path: the function
        # existed but nothing ever called it.)
        from matching.engine import batch_score_applications
        batch_score_applications(instance)
        return Response(JobDetailSerializer(instance, context={'request': request}).data)


class JobDeleteView(generics.DestroyAPIView):
    """
    Soft-delete: sets is_active=False and deleted_at timestamp.
    Hard deletion would cascade-delete all linked applications and lose history.
    """
    permission_classes = [IsRecruiter, CanManageJobs]

    def get_queryset(self):
        return Job.objects.manageable_by(self.request.user)

    def perform_destroy(self, instance):
        from django.utils import timezone
        instance.is_active = False
        if hasattr(instance, 'deleted_at'):
            instance.deleted_at = timezone.now()
            instance.save(update_fields=['is_active', 'deleted_at'])
        else:
            instance.save(update_fields=['is_active'])


class JobToggleActiveView(APIView):
    permission_classes = [IsRecruiter, CanManageJobs]

    def post(self, request, pk):
        job = get_object_or_404(Job.objects.manageable_by(request.user), pk=pk)
        job.is_active = not job.is_active
        job.save(update_fields=['is_active'])
        return Response({'is_active': job.is_active, 'id': str(job.id)})


class SaveJobView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        if request.user.role != User.CANDIDATE:
            return Response({'detail': 'Only candidates can save jobs.'}, status=403)
        job = get_object_or_404(Job, pk=pk, is_active=True)
        saved, created = SavedJob.objects.get_or_create(candidate=request.user, job=job)
        if not created:
            saved.delete()
            return Response({'saved': False})
        return Response({'saved': True})


class SavedJobsListView(generics.ListAPIView):
    serializer_class = SavedJobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedJob.objects.filter(
            candidate=self.request.user
        ).select_related('job__recruiter__recruiter_profile')
