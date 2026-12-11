from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.notifications import notify
from accounts.utils import PHONE_PATTERN, looks_like_phone, normalize_phone
from jobs.models import Job
from jobs.services import open_job
from workforce.models import WagePayment
from workforce.services import application_money

from . import daraja
from .models import MpesaPayment, PostingFee, Subscription
from .services import activate_subscription, quote_posting_fee


RETRY_DELAY = timedelta(minutes=2)
STATUS_CHECK_INTERVAL = timedelta(seconds=15)
Status, Payout = MpesaPayment.Status, MpesaPayment.Payout
OPEN = MpesaPayment.OPEN_STATUSES
BLOCKING = (*OPEN, Status.SUCCEEDED)


def job_fee(job):
    fee = getattr(job, "posting_fee", None)
    if fee:
        return {"amount": fee.amount, "reason": fee.reason, "explanation": fee.get_status_display(),
                "tier": None, "standard_fee": fee.amount}
    quote = quote_posting_fee(job.employer, job.workers_required)
    in_progress = job.mpesa_payments.filter(status__in=OPEN).first()
    if in_progress:
        quote.update(amount=in_progress.amount, reason=PostingFee.Reason.STANDARD, explanation="M-Pesa payment in progress.")
    return quote


def _phone(raw):
    phone = normalize_phone(raw)
    if not looks_like_phone(raw) or not PHONE_PATTERN.fullmatch(phone):
        raise ValidationError("Enter a valid Kenyan mobile number for M-Pesa.")
    return "254" + phone[1:]


def _failure_message(description):
    return str(description or "M-Pesa did not complete the payment.")[:255]


def _reserve(target, amount, raw_phone, blocking, **destination):
    """Return the payment already in progress, or create a new one. Never two at once."""
    existing = target.mpesa_payments.filter(status__in=blocking).first()
    if existing:
        return existing, None
    if amount <= 0 or amount != amount.to_integral_value():
        raise ValidationError("M-Pesa needs a positive amount in whole shillings.")
    payment = MpesaPayment(amount=amount, phone=_phone(raw_phone), **destination)
    try:
        callback = daraja.public_url("api:mpesa_callback", payment.callback_token)
    except daraja.DarajaRejected as error:
        raise ValidationError(str(error)) from error
    payment.save(force_insert=True)
    return payment, callback


def reserve_job_payment(job, phone):
    fee = getattr(job, "posting_fee", None)
    if job.status == Job.Status.DRAFT:
        amount = job_fee(job)["amount"]
    elif fee and fee.status == PostingFee.Status.DUE:
        amount = fee.amount
    else:
        raise ValidationError("There is no posting fee to pay for this job.")
    return _reserve(job, amount, phone, BLOCKING, job=job)


def reserve_subscription_payment(subscription, phone):
    if subscription.status != Subscription.Status.PENDING:
        raise ValidationError("This subscription is no longer waiting for payment.")
    return _reserve(subscription, subscription.amount, phone, BLOCKING, subscription=subscription)


def reserve_wage_payment(application, amount, phone):
    try:
        amount = Decimal(str(amount))
    except InvalidOperation:
        amount = Decimal("NaN")
    if not amount.is_finite():
        raise ValidationError("Enter the amount in whole shillings.")
    money = application_money(application)
    if money["in_transit"]:
        raise ValidationError(f"KES {money['in_transit']:,.0f} is still being sent to this worker. "
                              "Wait for it to finish, or send it again if it failed.")
    if amount > money["balance"]:
        raise ValidationError(f"The balance owed is only KES {money['balance']:,.0f}.")
    return _reserve(application, amount, phone, OPEN, application=application)


def send_payment_request(payment, callback):
    if callback is None:
        return payment
    starting = MpesaPayment.objects.filter(pk=payment.pk, status=Status.STARTING)
    try:
        checkout_id, merchant_id = daraja.start_checkout(payment, callback)
    except daraja.DarajaError as error:
        starting.update(status=Status.FAILED, message=str(error)[:255])
    else:
        starting.update(status=Status.PENDING, checkout_id=checkout_id, merchant_id=merchant_id, message="")
    payment.refresh_from_db()
    return payment


@transaction.atomic
def _finish_payment(payment, paid, message):
    payment = MpesaPayment.objects.select_for_update().get(pk=payment.pk)
    if payment.status not in OPEN:
        return payment
    payment.status = Status.SUCCEEDED if paid else Status.FAILED
    payment.message = message
    payment.save(update_fields=["status", "message"])
    if not paid:
        return payment

    if payment.job_id:
        job = Job.objects.select_for_update().get(pk=payment.job_id)
        fee = getattr(job, "posting_fee", None) or PostingFee(
            job=job, employer=job.employer, workers_required=job.workers_required,
            amount=payment.amount, reason=PostingFee.Reason.STANDARD)
        fee.status = PostingFee.Status.PAID
        fee.paid_at = timezone.now()
        fee.save()
        if job.status == Job.Status.DRAFT:
            open_job(job)
    elif payment.subscription_id:
        subscription = Subscription.objects.select_for_update().get(pk=payment.subscription_id)
        if subscription.status == Subscription.Status.PENDING:
            activate_subscription(subscription)
    else:
        transaction.on_commit(lambda: start_payout(payment))
    return payment


def check_payment(payment):
    """Ask M-Pesa about an open payment, at most every few seconds. Needed when the callback never arrives."""
    if not payment.checkout_id or payment.status not in OPEN:
        return payment
    now = timezone.now()
    claimed = (MpesaPayment.objects.filter(pk=payment.pk, status__in=OPEN)
               .filter(Q(checked_at__isnull=True) | Q(checked_at__lte=now - STATUS_CHECK_INTERVAL))
               .update(checked_at=now))
    if not claimed:
        payment.refresh_from_db()
        return payment
    try:
        result = daraja.query_checkout(payment.checkout_id)
    except daraja.DarajaError:
        return payment
    code = str(result.get("ResultCode", ""))
    if str(result.get("ResponseCode")) != "0" or not code.isdecimal() or code == "4999":
        return payment
    paid = code == "0"
    return _finish_payment(payment, paid, "" if paid else _failure_message(result.get("ResultDesc")))


def retry_available(payment):
    return payment.status in OPEN and timezone.now() >= payment.created_at + RETRY_DELAY


def release_payment(payment):
    if payment.status not in OPEN:
        return payment
    if not retry_available(payment):
        raise ValidationError("You can try again after two minutes without a result.")
    payment = check_payment(payment)
    if payment.status in OPEN:
        payment.status = Status.SUPERSEDED
        payment.message = "No result came back from M-Pesa. You can try again."
        payment.save(update_fields=["status", "message"])
    return payment


def _callback_receipt(payment, callback):
    metadata = callback.get("CallbackMetadata")
    items = metadata.get("Item") if isinstance(metadata, dict) else None
    if not isinstance(items, list):
        return ""
    values = {item["Name"]: item.get("Value") for item in items if isinstance(item, dict) and "Name" in item}
    try:
        amount = Decimal(str(values.get("Amount")))
    except InvalidOperation:
        return ""
    receipt = values.get("MpesaReceiptNumber")
    return receipt if amount == payment.amount and isinstance(receipt, str) and 0 < len(receipt) <= 40 else ""


@transaction.atomic
def record_callback(callback_token, callback):
    payment = MpesaPayment.objects.select_for_update().filter(callback_token=callback_token).first()
    checkout_id, merchant_id = callback.get("CheckoutRequestID"), callback.get("MerchantRequestID")
    code = str(callback.get("ResultCode", ""))
    if not payment or not checkout_id or not merchant_id or not code.isdecimal():
        return None
    if payment.checkout_id and payment.checkout_id != checkout_id:
        return None
    if MpesaPayment.objects.filter(checkout_id=checkout_id).exclude(pk=payment.pk).exists():
        return None
    paid = code == "0"
    receipt = _callback_receipt(payment, callback) if paid else ""
    if paid and not receipt:
        return None
    if payment.status == Status.SUCCEEDED and receipt and not payment.receipt:
        # A status check confirmed the payment first; the callback still carries the receipt.
        payment.receipt = receipt
        payment.save(update_fields=["receipt"])
        return payment
    if payment.status not in OPEN:
        return None
    payment.receipt = receipt
    payment.checkout_id = payment.checkout_id or checkout_id
    payment.merchant_id = payment.merchant_id or merchant_id
    payment.save(update_fields=["checkout_id", "merchant_id", "receipt"])
    return _finish_payment(payment, paid, "" if paid else _failure_message(callback.get("ResultDesc")))


def _payout_failed(payment, reason):
    MpesaPayment.objects.filter(pk=payment.pk).update(payout_status=Payout.FAILED, payout_message=reason[:255])
    application = payment.application
    notify(application.job.employer.user, "Wages not sent yet",
           f"KES {payment.amount:,.0f} for {application.worker.user.display_name} could not be sent. "
           "Open Attendance & Payments to try again.", "/employer/payments")


def start_payout(payment):
    """Send collected wages to the worker. Also retries a failed or timed-out transfer."""
    timed_out = Q(payout_status=Payout.SENDING, payout_started_at__lt=timezone.now() - MpesaPayment.PAYOUT_TIMEOUT)
    claimed = (MpesaPayment.objects
               .filter(Q(payout_status__in=("", Payout.FAILED)) | timed_out,
                       pk=payment.pk, status=Status.SUCCEEDED, application__isnull=False)
               .update(payout_status=Payout.SENDING, payout_message="", payout_started_at=timezone.now()))
    if not claimed:
        payment.refresh_from_db()
        return payment
    payment = MpesaPayment.objects.select_related("application__worker__user", "application__job__employer__user").get(pk=payment.pk)
    try:
        result_url = daraja.public_url("api:mpesa_payout", payment.callback_token)
        # In the sandbox every wage goes to one registered test number, because Safaricom rejects any other.
        phone = getattr(settings, "MPESA_SANDBOX_PAYOUT_PHONE", "") or "254" + payment.application.worker.user.phone[1:]
        daraja.send_wages(payment, phone, result_url)
    except daraja.DarajaError as error:
        _payout_failed(payment, str(error))
    payment.refresh_from_db()
    return payment


@transaction.atomic
def record_payout_result(callback_token, result):
    # FAILED is accepted too, so a late result can still correct a transfer that timed out.
    payment = (MpesaPayment.objects.select_for_update()
               .filter(callback_token=callback_token, payout_status__in=(Payout.SENDING, Payout.FAILED))
               .select_related("application__worker__user", "application__job__employer__user").first())
    if not payment:
        return None
    application = payment.application
    job = application.job
    worker, employer = application.worker.user, job.employer
    if str(result.get("ResultCode", "")) != "0":
        if payment.payout_status == Payout.SENDING:
            _payout_failed(payment, str(result.get("ResultDesc") or "M-Pesa could not send the wages."))
        return payment
    receipt = str(result.get("TransactionID") or "")[:40]
    payment.payout_status, payment.payout_receipt, payment.payout_message = Payout.PAID, receipt, ""
    payment.save(update_fields=["payout_status", "payout_receipt", "payout_message"])
    WagePayment.objects.create(application=application, amount=payment.amount, method=WagePayment.Method.MPESA,
                               reference=receipt, note="Paid through KaziFlex")
    notify(worker, "Wages received",
           f"{employer.business_name} paid you KES {payment.amount:,.0f} for '{job.title}'. M-Pesa code {receipt}.", "/worker/jobs")
    notify(employer.user, "Wages sent", f"KES {payment.amount:,.0f} was sent to {worker.display_name}.", "/employer/payments")
    return payment
