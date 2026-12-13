from decimal import ROUND_HALF_UP, Decimal

from billing.models import MpesaPayment

ZERO = Decimal("0")


def application_money(application):
    job = application.job
    records = [r for r in application.attendance_records.all() if r.present]
    if job.pay_basis == "daily":
        earned = job.pay_amount * len(records)
    elif job.pay_basis == "weekly":
        # Each day present earns an equal share of the week, rounded once on the total to whole shillings.
        earned = (job.pay_amount * len(records) / job.work_days).quantize(Decimal("1"), ROUND_HALF_UP)
    else:
        earned = job.pay_amount * sum((r.hours or ZERO for r in records), ZERO)
    paid = sum((p.amount for p in application.payments.all()), ZERO)
    in_transit = sum((p.amount for p in application.mpesa_payments.all() if p.is_sending), ZERO)
    return {"days_present": len(records), "earned": earned, "paid": paid, "balance": earned - paid, "in_transit": in_transit}


def payment_state(application, money):
    """paid, processing, failed, pending or none: one answer for every dashboard."""
    if money["earned"] <= 0:
        return "none"
    if money["balance"] <= 0:
        return "paid"
    latest = next(iter(application.mpesa_payments.all()), None)
    if latest is None:
        return "pending"
    if latest.outcome == "pending":
        return "processing"
    return "failed" if latest.payout_state == MpesaPayment.Payout.FAILED else "pending"


def attendance_state(application):
    """present, absent or not_marked, from the latest attendance record."""
    latest = next(iter(application.attendance_records.all()), None)
    return "not_marked" if latest is None else "present" if latest.present else "absent"


def job_payment_summary(job):
    """For a completed job: how many workers who earned wages have been paid in full."""
    if job.status != "completed":
        return None
    applications = job.applications.filter(status="accepted").prefetch_related("attendance_records", "payments", "mpesa_payments")
    owed = [application_money(a) for a in applications]
    eligible = [m for m in owed if m["earned"] > 0]
    paid = sum(1 for m in eligible if m["balance"] <= 0)
    return {"eligible": len(eligible), "paid": paid, "all_paid": paid == len(eligible)}
