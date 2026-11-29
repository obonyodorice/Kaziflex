from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.PhoneLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),        
    path("join/<str:role>/", views.register, name="register"),     
    path("dashboard/", views.dashboard, name="dashboard"),
    path("worker/profile/", views.worker_profile, name="worker_profile"),
    path("worker/<int:pk>/", views.worker_detail, name="worker_detail"),
    path("employer/profile/", views.employer_profile, name="employer_profile"),
    path("notifications/", views.notification_list, name="notifications"),
    path("notifications/<int:pk>/open/", views.notification_open, name="notification_open"),
    path("notifications/read-all/", views.notifications_read_all, name="notifications_read_all"),
]
