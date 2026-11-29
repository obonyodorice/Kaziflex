from django.urls import path

from . import admin_views, views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),

    path("portal/", admin_views.admin_dashboard, name="admin_dashboard"),
    path("portal/users/", admin_views.admin_users, name="admin_users"),
    path("portal/users/<int:pk>/action/", admin_views.admin_user_action, name="admin_user_action"),
    path("portal/jobs/", admin_views.admin_jobs, name="admin_jobs"),
    path("portal/jobs/<int:pk>/moderate/", admin_views.admin_job_moderate, name="admin_job_moderate"),
    path("portal/subscriptions/", admin_views.admin_subscriptions, name="admin_subscriptions"),
    path("portal/subscriptions/<int:pk>/action/", admin_views.admin_subscription_action, name="admin_subscription_action"),
    path("portal/complaints/", admin_views.admin_complaints, name="admin_complaints"),
    path("portal/complaints/<int:pk>/update/", admin_views.admin_complaint_update, name="admin_complaint_update"),
]