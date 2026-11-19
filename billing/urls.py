from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("employer/subscription/", views.plans, name="plans"),
    path("employer/subscription/<int:pk>/subscribe/", views.subscribe, name="subscribe"),
]
