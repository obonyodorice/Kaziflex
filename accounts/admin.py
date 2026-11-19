from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import EmployerProfile, Notification, User, WorkerProfile


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "first_name", "phone", "role", "is_verified", "is_active", "date_joined")
    list_filter = ("role", "is_verified", "is_active")
    search_fields = ("username", "first_name", "phone")
    fieldsets = DjangoUserAdmin.fieldsets + (("KaziFlex", {"fields": ("role", "phone", "is_verified")}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (("KaziFlex", {"fields": ("role", "phone", "is_verified")}),)
    actions = ["mark_verified"]

    @admin.action(description="Mark selected users as verified")
    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True)


@admin.register(WorkerProfile)
class WorkerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "location", "experience_years", "is_available", "created_at")
    list_filter = ("is_available", "skills")
    search_fields = ("user__first_name", "user__phone", "location")


@admin.register(EmployerProfile)
class EmployerProfileAdmin(admin.ModelAdmin):
    list_display = ("business_name", "user", "location", "created_at")
    search_fields = ("business_name", "user__phone", "location")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "is_read", "created_at")
    list_filter = ("is_read",)
