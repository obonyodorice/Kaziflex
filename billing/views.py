from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import employer_required

from .models import Plan, Subscription
from .services import current_subscription


@employer_required
def plans(request):
    """Employer sees the subscription plans and any subscription they already have."""
    employer = request.user.employer_profile
    return render(request, "billing/plans.html", {
        "plans": Plan.objects.filter(is_active=True),
        "current": current_subscription(employer),
        "pending": employer.subscriptions.filter(status=Subscription.Status.PENDING).select_related("plan").first(),
        "posting_fees": employer.posting_fees.select_related("job")[:10],
    })


@employer_required
@require_POST
def subscribe(request, pk):
    """Requests a plan. An administrator activates it once payment is confirmed (M-Pesa will be automated later)."""
    plan = get_object_or_404(Plan, pk=pk, is_active=True)
    employer = request.user.employer_profile
    if employer.subscriptions.filter(status=Subscription.Status.PENDING).exists():
        messages.error(request, "You already have a subscription request waiting for payment.")
    else:
        Subscription.objects.create(employer=employer, plan=plan, amount=plan.monthly_price)
        messages.success(request, f"{plan.name} requested. We will activate it as soon as your payment is confirmed.")
    return redirect("billing:plans")
