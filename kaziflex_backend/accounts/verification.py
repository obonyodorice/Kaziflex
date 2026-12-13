from django.db import transaction
from django.db.models import Q

from .models import User, WorkerProfile
from .notifications import notify


def _profile_link(user):
    return f"/accounts/{'employer' if user.is_employer else 'worker'}/profile"


@transaction.atomic
def approve_id(profile):
    profile.id_status = WorkerProfile.IdStatus.APPROVED
    profile.id_note = ""
    profile.save(update_fields=["id_status", "id_note"])
    profile.user.is_verified = True
    profile.user.save(update_fields=["is_verified"])
    notify(profile.user, "Account verified", "Your ID was checked and your KaziFlex account is now verified.", _profile_link(profile.user))


@transaction.atomic
def reject_id(profile, reason=""):
    profile.id_status = WorkerProfile.IdStatus.REJECTED
    profile.id_note = (reason or "The photo was not clear enough.")[:200]
    profile.save(update_fields=["id_status", "id_note"])
    profile.user.is_verified = False
    profile.user.save(update_fields=["is_verified"])
    notify(profile.user, "ID not accepted", profile.id_note + " Please upload a clear photo of the front of your ID.", _profile_link(profile.user))


def tell_admins_about_new_id(profile):
    for admin in User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_superuser=True), is_active=True):
        notify(admin, "New ID to review", f"{profile.user.display_name} sent an ID photo for verification.", "/portal/users")
