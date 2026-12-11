from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.models import MpesaPayment, Subscription
from billing.payments import (
    check_payment, record_callback, record_payout_result, release_payment, reserve_job_payment,
    reserve_subscription_payment, reserve_wage_payment, send_payment_request, start_payout,
)
from jobs.models import Application, Job

from .permissions import IsEmployer
from .serializers import MpesaPaymentSerializer


def latest_payment(target):
    payment = target.mpesa_payments.first() if target else None
    return MpesaPaymentSerializer(payment).data if payment else None


def _started(payment, callback):
    """Send the STK push (once) and answer with the payment's current state."""
    return Response(MpesaPaymentSerializer(send_payment_request(payment, callback)).data, status=status.HTTP_202_ACCEPTED)


class PaymentPhoneSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=24)


class WagePaymentSerializer(PaymentPhoneSerializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)


class JobPaymentView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        data = PaymentPhoneSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            job = get_object_or_404(Job.objects.select_for_update(), pk=pk, employer=request.user.employer_profile)
            payment, callback = reserve_job_payment(job, data.validated_data["phone"])
        return _started(payment, callback)


class SubscriptionPaymentView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        data = PaymentPhoneSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            subscription = get_object_or_404(Subscription.objects.select_for_update(), pk=pk,
                                             employer=request.user.employer_profile)
            payment, callback = reserve_subscription_payment(subscription, data.validated_data["phone"])
        return _started(payment, callback)


class WagePaymentView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request, pk):
        application = get_object_or_404(Application, pk=pk, job__employer=request.user.employer_profile)
        return Response(latest_payment(application))

    def post(self, request, pk):
        data = WagePaymentSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            application = get_object_or_404(
                Application.objects.select_for_update().select_related("job", "worker__user"),
                pk=pk, job__employer=request.user.employer_profile, status=Application.Status.ACCEPTED)
            payment, callback = reserve_wage_payment(application, data.validated_data["amount"], data.validated_data["phone"])
        return _started(payment, callback)


def _owned_payment(request, pk):
    employer = request.user.employer_profile
    owned = MpesaPayment.objects.filter(
        Q(job__employer=employer) | Q(subscription__employer=employer) | Q(application__job__employer=employer))
    return get_object_or_404(owned, pk=pk)


class PaymentStatusView(APIView):
    permission_classes = [IsEmployer]

    def get(self, request, pk):
        payment = check_payment(_owned_payment(request, pk))
        return Response(MpesaPaymentSerializer(payment).data, headers={"Cache-Control": "no-store"})


class PaymentRetryView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        payment = release_payment(_owned_payment(request, pk))
        return Response(MpesaPaymentSerializer(payment).data)


class PayoutRetryView(APIView):
    permission_classes = [IsEmployer]

    def post(self, request, pk):
        payment = start_payout(_owned_payment(request, pk))
        return Response(MpesaPaymentSerializer(payment).data)


class MpesaCallbackView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]

    def post(self, request, pk):
        body = request.data.get("Body") if isinstance(request.data, dict) else None
        callback = body.get("stkCallback") if isinstance(body, dict) else None
        if isinstance(callback, dict):
            record_callback(pk, callback)
        return Response({"ResultCode": 0, "ResultDesc": "Accepted"})


class MpesaPayoutCallbackView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]

    def post(self, request, pk):
        result = request.data.get("Result") if isinstance(request.data, dict) else None
        if isinstance(result, dict):
            record_payout_result(pk, result)
        return Response({"ResultCode": 0, "ResultDesc": "Accepted"})
