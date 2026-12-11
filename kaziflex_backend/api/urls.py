from django.urls import path

from . import admin_views, payment_views, views

app_name = "api"

urlpatterns = [
    path("auth/register/<str:role>/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
    path("auth/me/", views.MeView.as_view(), name="me"),
    path("profile/", views.ProfileView.as_view(), name="profile"),

    path("home/", views.HomeView.as_view(), name="home"),
    path("categories/", views.CategoryListView.as_view(), name="categories"),
    path("billing/plans/", views.PlansView.as_view(), name="plans"),
    path("jobs/", views.JobListView.as_view(), name="jobs"),
    path("jobs/<int:pk>/", views.JobDetailView.as_view(), name="job_detail"),

    path("jobs/<int:pk>/apply/", views.ApplyView.as_view(), name="apply"),
    path("worker/dashboard/", views.WorkerDashboardView.as_view(), name="worker_dashboard"),
    path("worker/applications/", views.WorkerApplicationsView.as_view(), name="worker_applications"),
    path("worker/applications/<int:pk>/withdraw/", views.WithdrawView.as_view(), name="withdraw"),
    path("worker/applications/<int:pk>/rate/", views.RateView.as_view(), name="rate_employer"),

    path("employer/dashboard/", views.EmployerDashboardView.as_view(), name="employer_dashboard"),
    path("employer/jobs/", views.EmployerJobsView.as_view(), name="employer_jobs"),
    path("employer/jobs/<int:pk>/", views.EmployerJobDetailView.as_view(), name="employer_job"),
    path("employer/jobs/<int:pk>/fee/", views.JobFeeView.as_view(), name="job_fee"),
    path("employer/jobs/<int:pk>/payment/", payment_views.JobPaymentView.as_view(), name="job_payment"),
    path("employer/jobs/<int:pk>/publish/", views.JobPublishView.as_view(), name="job_publish"),
    path("employer/jobs/<int:pk>/action/", views.JobActionView.as_view(), name="job_action"),
    path("employer/jobs/<int:pk>/applicants/", views.JobApplicantsView.as_view(), name="job_applicants"),
    path("employer/applications/<int:pk>/decide/", views.DecideView.as_view(), name="decide"),

    path("employer/workers/", views.FindWorkersView.as_view(), name="find_workers"),
    path("workers/<int:pk>/", views.WorkerDetailView.as_view(), name="worker_detail"),
    path("employer/workforce/", views.WorkforceView.as_view(), name="workforce"),
    path("employer/attendance/", views.AttendanceView.as_view(), name="attendance"),
    path("employer/applications/<int:pk>/attendance/", views.MarkAttendanceView.as_view(), name="mark_attendance"),
    path("employer/applications/<int:pk>/payments/", views.PaymentsView.as_view(), name="payments"),
    path("employer/applications/<int:pk>/rate/", views.RateView.as_view(), name="rate_worker"),
    path("employer/subscription/", views.SubscriptionView.as_view(), name="subscription"),
    path("employer/subscription/<int:pk>/subscribe/", views.SubscribeView.as_view(), name="subscribe"),
    path("employer/subscriptions/<int:pk>/payment/", payment_views.SubscriptionPaymentView.as_view(), name="subscription_payment"),
    path("employer/mpesa/payments/<uuid:pk>/", payment_views.PaymentStatusView.as_view(), name="mpesa_payment_status"),
    path("employer/mpesa/payments/<uuid:pk>/retry/", payment_views.PaymentRetryView.as_view(), name="mpesa_payment_retry"),
    path("employer/mpesa/payments/<uuid:pk>/payout/", payment_views.PayoutRetryView.as_view(), name="mpesa_payout_retry"),
    path("employer/applications/<int:pk>/wage-payment/", payment_views.WagePaymentView.as_view(), name="wage_payment"),
    path("billing/mpesa/callback/<uuid:pk>/", payment_views.MpesaCallbackView.as_view(), name="mpesa_callback"),
    path("billing/mpesa/payout/<uuid:pk>/", payment_views.MpesaPayoutCallbackView.as_view(), name="mpesa_payout"),

    path("admin/dashboard/", admin_views.AdminDashboardView.as_view(), name="admin_dashboard"),
    path("admin/users/", admin_views.AdminUsersView.as_view(), name="admin_users"),
    path("admin/users/<int:pk>/action/", admin_views.AdminUserActionView.as_view(), name="admin_user_action"),
    path("admin/users/<int:pk>/id-photo/", admin_views.AdminUserIdPhotoView.as_view(), name="admin_user_id_photo"),
    path("admin/jobs/", admin_views.AdminJobsView.as_view(), name="admin_jobs"),
    path("admin/jobs/<int:pk>/moderate/", admin_views.AdminJobModerateView.as_view(), name="admin_job_moderate"),
    path("admin/subscriptions/", admin_views.AdminSubscriptionsView.as_view(), name="admin_subscriptions"),
    path("admin/subscriptions/<int:pk>/action/", admin_views.AdminSubscriptionActionView.as_view(), name="admin_subscription_action"),
    path("admin/complaints/", admin_views.AdminComplaintsView.as_view(), name="admin_complaints"),
    path("admin/complaints/<int:pk>/update/", admin_views.AdminComplaintUpdateView.as_view(), name="admin_complaint_update"),

    path("notifications/", views.NotificationListView.as_view(), name="notifications"),
    path("notifications/read-all/", views.NotificationsReadAllView.as_view(), name="notifications_read_all"),
    path("notifications/<int:pk>/read/", views.NotificationReadView.as_view(), name="notification_read"),
    path("complaints/", views.ComplaintView.as_view(), name="complaints"),
]
