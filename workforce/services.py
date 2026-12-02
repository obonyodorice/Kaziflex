from decimal import Decimal


def application_money(application):

    job = application.job
    records = [r for r in application.attendance_records.all() if r.present]
    if job.pay_basis == "daily":
        earned = job.pay_amount * len(records)
    else:
        earned = job.pay_amount * sum((r.hours or Decimal("0") for r in records), Decimal("0"))
    paid = sum((p.amount for p in application.payments.all()), Decimal("0"))
    return {"days_present": len(records), "earned": earned, "paid": paid, "balance": earned - paid}
