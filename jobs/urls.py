from django.urls import path

from . import employer_views, views

app_name = "jobs"

urlpatterns = [
path("jobs/", views.job_list, name="list"),
    path("jobs/<int:pk>/", views.job_detail, name="detail"),

    # Worker portal
    path("jobs/<int:pk>/apply/", views.apply_job, name="apply"),
    path("applications/<int:pk>/withdraw/", views.withdraw_application, name="withdraw"),
    path("worker/dashboard/", views.worker_dashboard, name="worker_dashboard"),
    path("worker/jobs/", views.my_jobs_page, name="my_applications"),
    path("worker/jobs/active/", views.my_jobs_page, {"tab": "active"}, name="active"),
    path("worker/jobs/completed/", views.my_jobs_page, {"tab": "completed"}, name="completed"),

    # Employer portal
    path("employer/dashboard/", employer_views.employer_dashboard, name="employer_dashboard"),
    path("employer/jobs/", employer_views.my_jobs, name="my_jobs"),
    path("employer/jobs/new/", employer_views.post_job, name="post"),
    path("employer/jobs/<int:pk>/confirm/", employer_views.confirm_job, name="confirm"),
    path("employer/jobs/<int:pk>/edit/", employer_views.edit_job, name="edit"),
    path("employer/jobs/<int:pk>/action/", employer_views.job_action, name="job_action"),
    path("employer/jobs/<int:pk>/applicants/", employer_views.job_applicants, name="applicants"),
    path("employer/applications/<int:pk>/decide/", employer_views.application_decision, name="decide"),
    path("employer/find-workers/", employer_views.find_workers, name="find_workers"),

    path("support/complaint/", views.submit_complaint, name="complaint"),
]
