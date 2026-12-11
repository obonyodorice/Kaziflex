from django.contrib import admin

from .models import FeeTier, MpesaPayment, Plan, PostingFee, Subscription
from .services import activate_subscription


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

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == Subscription.Status.ACTIVE and (obj.started_on is None or obj.expires_on is None):
            activate_subscription(obj, started_on=obj.started_on, expires_on=obj.expires_on)


@admin.register(PostingFee)
class PostingFeeAdmin(admin.ModelAdmin):
    list_display = ("job", "employer", "workers_required", "amount", "reason", "status", "created_at")
    list_filter = ("status", "reason")


@admin.register(MpesaPayment)
class MpesaPaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "subscription", "application", "amount", "status", "receipt", "payout_status", "created_at")
    list_filter = ("status", "payout_status")
    search_fields = ("checkout_id", "receipt", "payout_receipt")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
