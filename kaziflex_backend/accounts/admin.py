from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html

from .models import EmployerProfile, Notification, User, WorkerProfile
from .verification import approve_id, reject_id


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
    list_display = ("user", "location", "id_number", "id_status", "experience_years", "is_available", "created_at")
    list_filter = ("id_status", "is_available", "skills")
    search_fields = ("user__first_name", "user__phone", "location", "id_number")
    readonly_fields = ("id_photo_preview",)
    exclude = ("id_photo",)
    actions = ["approve_ids", "reject_ids"]

    def get_urls(self):
        custom = path("<int:pk>/id-photo/", self.admin_site.admin_view(self.id_photo_view), name="accounts_workerprofile_id_photo")
        return [custom] + super().get_urls()

    def id_photo_view(self, request, pk):
        profile = get_object_or_404(WorkerProfile, pk=pk)
        if not profile.id_photo:
            raise Http404
        return FileResponse(profile.id_photo.open("rb"))

    @admin.display(description="ID photo (front)")
    def id_photo_preview(self, profile):
        if not profile.pk or not profile.id_photo:
            return "No ID photo sent"
        url = reverse("admin:accounts_workerprofile_id_photo", args=[profile.pk])
        return format_html('<a href="{0}" target="_blank"><img src="{0}" style="max-width:420px;border-radius:8px"></a>', url)

    @admin.action(description="Approve selected IDs and verify the workers")
    def approve_ids(self, request, queryset):
        for profile in queryset.exclude(id_photo=""):
            approve_id(profile)

    @admin.action(description="Reject selected IDs")
    def reject_ids(self, request, queryset):
        for profile in queryset.exclude(id_photo=""):
            reject_id(profile)


@admin.register(EmployerProfile)
class EmployerProfileAdmin(admin.ModelAdmin):
    list_display = ("business_name", "user", "location", "created_at")
    search_fields = ("business_name", "user__phone", "location")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "is_read", "created_at")
    list_filter = ("is_read",)
