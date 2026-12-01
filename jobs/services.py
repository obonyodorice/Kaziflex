from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from accounts.notifications import notify
from billing.services import record_posting_fee

from .models import Application, Job
from .rules import capacity_status

def refresh_job_status(job):
    if job.status not in Job.RECRUITING_STATUSES:
        return
    new_status = capacity_status(job.workers_required, job.workers_recruited)
    if new_status != job.status:
        job.status = new_status
        job.save(update_fields=["status", "updated_at"])


@transaction.atomic
def publish_job(job):
    if job.status != Job.Status.DRAFT:
        raise ValidationError("This job has already been published.")
    fee = record_posting_fee(job)
    job.status = Job.Status.OPEN
    job.published_at = timezone.now()
    job.save(update_fields=["status", "published_at", "updated_at"])
    return fee

JOB_ACTIONS = {
    "start": ((Job.Status.OPEN, Job.Status.ALMOST_FULL, Job.Status.FULL), Job.Status.IN_PROGRESS),
    "complete": ((Job.Status.IN_PROGRESS,), Job.Status.COMPLETED),
    "cancel": ((Job.Status.DRAFT, Job.Status.OPEN, Job.Status.ALMOST_FULL, Job.Status.FULL,
                Job.Status.IN_PROGRESS), Job.Status.CANCELLED),
}


@transaction.atomic
def change_job_status(job, action):
    allowed_from, new_status = JOB_ACTIONS[action]
    if job.status not in allowed_from:
        raise ValidationError(f"You cannot {action} a job that is {job.get_status_display().lower()}.")
    job.status = new_status
    job.save(update_fields=["status", "updated_at"])

    link = reverse("jobs:detail", args=[job.pk])
    if action == "cancel":
        for application in job.applications.exclude(status__in=["rejected", "withdrawn"]).select_related("worker__user"):
            notify(application.worker.user, "Job cancelled", f"'{job.title}' has been cancelled by the employer.", link)
    elif action == "complete":
        for application in job.applications.filter(status="accepted").select_related("worker__user"):
            notify(application.worker.user, "Job completed", f"'{job.title}' is marked as completed. You can now rate the employer.",
                   reverse("jobs:completed"))


def toggle_recruitment(job):
    if job.status not in (Job.Status.OPEN, Job.Status.ALMOST_FULL):
        raise ValidationError("You can only do this while the job is open.")
    job.recruitment_closed = not job.recruitment_closed
    job.save(update_fields=["recruitment_closed", "updated_at"])

@transaction.atomic
def apply_to_job(job, worker, note=""):
    job = Job.objects.select_for_update().get(pk=job.pk)
    if not job.is_open_for_applications:
        raise ValidationError("This job is not taking applications any more.")
    if Application.objects.filter(job=job, worker=worker).exists():
        raise ValidationError("You have already applied for this job.")
    application = Application.objects.create(job=job, worker=worker, note=note)
    notify(job.employer.user, "New application",
           f"{worker.user.display_name} applied for '{job.title}'.", reverse("jobs:applicants", args=[job.pk]))
    return application


@transaction.atomic
def withdraw_application(application):
    application = Application.objects.select_for_update().get(pk=application.pk)
    job = Job.objects.select_for_update().get(pk=application.job_id)
    if application.status in (Application.Status.WITHDRAWN, Application.Status.REJECTED):
        raise ValidationError("This application is already closed.")
    if job.status in (Job.Status.IN_PROGRESS, Job.Status.COMPLETED, Job.Status.CANCELLED):
        raise ValidationError("You can no longer withdraw from this job.")
    if application.status == Application.Status.ACCEPTED:
        job.workers_recruited = max(job.workers_recruited - 1, 0)   # the place is free again
        job.save(update_fields=["workers_recruited", "updated_at"])
        notify(job.employer.user, "A worker withdrew",
               f"{application.worker.user.display_name} withdrew from '{job.title}'.", reverse("jobs:applicants", args=[job.pk]))
    application.status = Application.Status.WITHDRAWN
    application.decided_at = timezone.now()
    application.save(update_fields=["status", "decided_at"])
    refresh_job_status(job)


@transaction.atomic
def decide_application(application, decision):
    application = Application.objects.select_for_update().select_related("worker__user").get(pk=application.pk)
    job = Job.objects.select_for_update().get(pk=application.job_id)
    previous = application.status
    link = reverse("jobs:detail", args=[job.pk])

    if decision == "accept":
        if previous == Application.Status.ACCEPTED:
            return application
        if previous == Application.Status.WITHDRAWN:
            raise ValidationError("This worker withdrew their application.")
        if job.status == Job.Status.FULL or job.workers_recruited >= job.workers_required:
            raise ValidationError("All positions are already filled.")
        if job.status not in (Job.Status.OPEN, Job.Status.ALMOST_FULL):
            raise ValidationError("This job is no longer recruiting.")
        job.workers_recruited += 1
        job.save(update_fields=["workers_recruited", "updated_at"])
        application.status = Application.Status.ACCEPTED
        notify(application.worker.user, "You got the job!", f"You have been selected for '{job.title}'.", link)

    elif decision == "reject":
        if previous == Application.Status.WITHDRAWN:
            raise ValidationError("This worker withdrew their application.")
        if previous == Application.Status.ACCEPTED:
            job.workers_recruited = max(job.workers_recruited - 1, 0)   # free the place again
            job.save(update_fields=["workers_recruited", "updated_at"])
        application.status = Application.Status.REJECTED
        notify(application.worker.user, "Application update", f"Your application for '{job.title}' was not successful this time.", link)

    elif decision == "shortlist":
        if previous != Application.Status.APPLIED:
            raise ValidationError("Only new applications can be shortlisted.")
        application.status = Application.Status.SHORTLISTED
        notify(application.worker.user, "You are shortlisted", f"The employer shortlisted you for '{job.title}'.", link)

    else:
        raise ValidationError("Unknown decision.")

    application.decided_at = timezone.now()
    application.save(update_fields=["status", "decided_at"])

    was_full = job.status == Job.Status.FULL
    refresh_job_status(job)
    if job.status == Job.Status.FULL and not was_full:
        notify(job.employer.user, "Job is full", f"All {job.workers_required} positions for '{job.title}' are filled.",
               reverse("jobs:applicants", args=[job.pk]))
    return application
