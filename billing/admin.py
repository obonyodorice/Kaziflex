from django.contrib import admin

from .models import FeeTier, Plan, PostingFee, Subscription


@admin.register(FeeTier)
class FeeTierAdmin(admin.ModelAdmin):
    list_display = ("min_workers", "max_workers", "fee")


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "monthly_price", "included_jobs", "is_active")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("employer", "plan", "status", "amount", "started_on", "expires_on")
    list_filter = ("status", "plan")


@admin.register(PostingFee)
class PostingFeeAdmin(admin.ModelAdmin):
    list_display = ("job", "employer", "workers_required", "amount", "reason", "status", "created_at")
    list_filter = ("status", "reason")
