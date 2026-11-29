from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Count, Q

from jobs.models import Job

from .models import Category, Testimonial

from accounts.decorators import employer_required

from billing.models import FeeTier, Plan, Subscription
from billing.services import current_subscription


@employer_required
def plans(request):
    employer = request.user.employer_profile
    return render(request, "billing/plans.html", {
        "plans": Plan.objects.filter(is_active=True),
        "current": current_subscription(employer),
        "pending": employer.subscriptions.filter(status=Subscription.Status.PENDING).select_related("plan").first(),
        "posting_fees": employer.posting_fees.select_related("job")[:10],
        "fee_tiers": FeeTier.objects.all(),
        "free_posting_available": not employer.posting_fees.exists(),
    })


@employer_required
@require_POST
def subscribe(request, pk):
    
    plan = get_object_or_404(Plan, pk=pk, is_active=True)
    employer = request.user.employer_profile
    if employer.subscriptions.filter(status=Subscription.Status.PENDING).exists():
        messages.error(request, "You already have a subscription request waiting for payment.")
    else:
        Subscription.objects.create(employer=employer, plan=plan, amount=plan.monthly_price)
        messages.success(request, f"{plan.name} requested. We will activate it as soon as your payment is confirmed.")
    return redirect("billing:plans")

def home(request):
    today = timezone.localdate()
    open_now = Q(jobs__moderation=Job.Moderation.APPROVED, jobs__published_at__isnull=False,
                 jobs__status__in=[Job.Status.OPEN, Job.Status.ALMOST_FULL], jobs__job_date__gte=today)
    featured = (Job.objects.visible().exclude(status=Job.Status.FULL)
                .select_related("category", "employer").order_by("job_date", "-created_at")[:6])
    return render(request, "core/home.html", {
        "categories": Category.objects.annotate(open_jobs=Count("jobs", filter=open_now, distinct=True)),
        "featured_jobs": featured,
        "fee_tiers": FeeTier.objects.all(),
        "plans": Plan.objects.filter(is_active=True),
        "testimonials": Testimonial.objects.filter(is_published=True)[:3],
    })