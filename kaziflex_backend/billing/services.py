from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from accounts.notifications import notify

from .models import FeeTier, PostingFee, Subscription
from .rules import decide_fee


def fee_tier_for(workers):
    for tier in FeeTier.objects.all():
        if workers >= tier.min_workers and (tier.max_workers is None or workers <= tier.max_workers):
            return tier
    return None


def current_subscription(employer):
    return (Subscription.objects.filter(employer=employer, status=Subscription.Status.ACTIVE,
                                        expires_on__gte=timezone.localdate()).select_related("plan").first())


def quote_posting_fee(employer, workers_required):
    first_posting = not PostingFee.objects.filter(employer=employer).exists()
    tier = fee_tier_for(workers_required)
    standard_fee = tier.fee if tier else 0

    subscription = current_subscription(employer)
    plan_covers = False
    if subscription:
        used = PostingFee.objects.filter(employer=employer, created_at__date__gte=subscription.started_on or subscription.created_at.date()).count()
        limit = subscription.plan.included_jobs
        plan_covers = limit is None or used < limit

    amount, reason = decide_fee(first_posting, plan_covers, standard_fee)
    explanations = {
        "intro_free": "This is your first job posting, so it is free.",
        "plan_included": f"This posting is covered by your {subscription.plan.name} subscription." if subscription else "",
        "standard": f"Posting fee for a job needing {workers_required} worker(s)." if tier else "No posting fee band is set for this number of workers.",
    }
    return {"amount": amount, "reason": reason, "explanation": explanations[reason], "tier": tier, "standard_fee": standard_fee}


def record_posting_fee(job, quote=None):
    if quote is None:
        quote = quote_posting_fee(job.employer, job.workers_required)
    return PostingFee.objects.create(
        job=job, employer=job.employer, workers_required=job.workers_required, amount=quote["amount"],
        reason=quote["reason"],
        status=PostingFee.Status.WAIVED if quote["amount"] == 0 else PostingFee.Status.DUE,
    )


def activate_subscription(subscription, *, started_on=None, expires_on=None):
    subscription.status = Subscription.Status.ACTIVE
    subscription.started_on = started_on or timezone.localdate()
    subscription.expires_on = expires_on or subscription.started_on + timedelta(days=30)
    subscription.save(update_fields=["status", "started_on", "expires_on"])
    notify(subscription.employer.user, "Subscription active",
           f"Your {subscription.plan.name} plan is active until {subscription.expires_on:%d %b %Y}.")


def revenue_totals():
    fees = PostingFee.objects
    return {
        "fees_paid": fees.filter(status=PostingFee.Status.PAID).aggregate(t=Sum("amount"))["t"] or 0,
        "fees_due": fees.filter(status=PostingFee.Status.DUE).aggregate(t=Sum("amount"))["t"] or 0,
        "subscriptions": Subscription.objects.filter(status__in=[Subscription.Status.ACTIVE, Subscription.Status.EXPIRED])
                                     .aggregate(t=Sum("amount"))["t"] or 0,
    }
