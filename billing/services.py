from django.db.models import Sum
from django.utils import timezone

from .models import FeeTier, PostingFee, Subscription
from .rules import decide_fee


def fee_tier_for(workers):
    """The FeeTier that applies to a job needing this many workers (or None if no tier matches)."""
    for tier in FeeTier.objects.all():
        if workers >= tier.min_workers and (tier.max_workers is None or workers <= tier.max_workers):
            return tier
    return None


def current_subscription(employer):
    return (Subscription.objects.filter(employer=employer, status=Subscription.Status.ACTIVE,
                                        expires_on__gte=timezone.localdate()).select_related("plan").first())


def quote_posting_fee(employer, workers_required):
    """Works out what posting a job costs. Shown to the employer BEFORE they confirm."""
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


def record_posting_fee(job):
    """Saves the fee when a job is published. Real payment (M-Pesa) will be added later, so a charged fee stays 'due'."""
    quote = quote_posting_fee(job.employer, job.workers_required)
    return PostingFee.objects.create(
        job=job, employer=job.employer, workers_required=job.workers_required, amount=quote["amount"],
        reason=quote["reason"],
        status=PostingFee.Status.WAIVED if quote["amount"] == 0 else PostingFee.Status.DUE,
    )


def revenue_totals():
    """Numbers for the admin revenue report."""
    fees = PostingFee.objects
    return {
        "fees_paid": fees.filter(status=PostingFee.Status.PAID).aggregate(t=Sum("amount"))["t"] or 0,
        "fees_due": fees.filter(status=PostingFee.Status.DUE).aggregate(t=Sum("amount"))["t"] or 0,
        "subscriptions": Subscription.objects.filter(status__in=[Subscription.Status.ACTIVE, Subscription.Status.EXPIRED])
                                     .aggregate(t=Sum("amount"))["t"] or 0,
    }