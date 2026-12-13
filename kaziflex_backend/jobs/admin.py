from django.contrib import admin

from .models import Application, Complaint, Job


class ApplicationInline(admin.TabularInline):
    model = Application
    extra = 0
    readonly_fields = ("worker", "applied_at", "decided_at")


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "employer", "category", "location", "workers_recruited", "workers_required",
                    "status", "moderation", "job_date")
    list_filter = ("status", "moderation", "category")
    search_fields = ("title", "location", "employer__business_name", "employer__user__first_name")
    readonly_fields = ("workers_recruited", "published_at", "created_at")
    inlines = [ApplicationInline]
    actions = ["flag_jobs", "approve_jobs"]

    @admin.action(description="Flag selected jobs for review")
    def flag_jobs(self, request, queryset):
        queryset.update(moderation=Job.Moderation.FLAGGED)

    @admin.action(description="Approve selected jobs")
    def approve_jobs(self, request, queryset):
        queryset.update(moderation=Job.Moderation.APPROVED)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("worker", "job", "status", "applied_at")
    list_filter = ("status",)


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("subject", "filed_by", "job", "status", "created_at")
    list_filter = ("status",)
