from django.urls import path

from . import views

app_name = "workforce"

urlpatterns = [
    path("employer/workforce/", views.workforce, name="workforce"),
    path("employer/attendance/", views.attendance, name="attendance"),
    path("employer/attendance/<int:application_pk>/mark/", views.mark_attendance, name="mark_attendance"),
    path("employer/payments/", views.workforce, {"mode": "payments"}, name="payments"),
    path("employer/payments/<int:application_pk>/new/", views.record_payment, name="record_payment"),
    path("employer/applications/<int:application_pk>/rate/", views.rate_worker, name="rate_worker"),
    path("worker/applications/<int:application_pk>/rate/", views.rate_employer, name="rate_employer"),
]