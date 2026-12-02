from django.contrib import admin

from .models import Attendance, Rating, WagePayment


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("application", "date", "present", "hours")
    list_filter = ("present",)


@admin.register(WagePayment)
class WagePaymentAdmin(admin.ModelAdmin):
    list_display = ("application", "amount", "method", "reference", "paid_at")
    list_filter = ("method",)


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("application", "given_by", "score", "created_at")
    list_filter = ("given_by", "score")
