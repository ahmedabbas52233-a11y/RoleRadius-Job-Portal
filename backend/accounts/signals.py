"""
Accounts signals.
The welcome/verification email is sent directly from RegisterView (accounts/views.py).

Invalidates the matching engine's cached candidate corpus whenever a
CandidateProfile is saved (skills, headline, bio, CV text, or open_to_work
all feed into the match text) — recruiters viewing "matched candidates"
should never see stale data after a candidate updates their profile.

Also removes a candidate's uploaded files (CV and avatar) from storage when
their profile is deleted, for example when the account is deleted. Django
does not delete files when a row is deleted, so without this the CV (personal
data) would stay in storage after the account had gone.
"""
import logging

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

logger = logging.getLogger('roleradius')


@receiver(post_save, sender='accounts.CandidateProfile')
def invalidate_candidate_cache_on_profile_save(sender, instance, **kwargs):
    from matching.engine import invalidate_candidate_corpus_cache
    invalidate_candidate_corpus_cache()


@receiver(post_delete, sender='accounts.CandidateProfile')
def delete_candidate_files_on_profile_delete(sender, instance, **kwargs):
    # Wait until the delete is committed, so a rolled-back delete never loses the file.
    for field in (instance.cv, instance.avatar):
        if not field:
            continue
        storage, name = field.storage, field.name

        def _remove(storage=storage, name=name):
            try:
                storage.delete(name)
            except Exception:
                logger.warning('Could not delete file %s after profile deletion', name, exc_info=True)

        transaction.on_commit(_remove)
