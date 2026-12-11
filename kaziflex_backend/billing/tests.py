import json
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch
from urllib.parse import urlsplit

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import EmployerProfile, User, WorkerProfile
from core.models import Category
from jobs.models import Application, Job
from workforce.models import Attendance

from . import daraja
from .models import MpesaPayment, Plan, PostingFee, Subscription


@override_settings(MPESA_CALLBACK_BASE_URL="https://callbacks.example.test")
class MpesaTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.get(slug="cleaning")
        cls.user = User.objects.create(username="0700012345", phone="0700012345", role=User.Role.EMPLOYER)
        cls.employer = EmployerProfile.objects.create(user=cls.user, business_name="Test employer", location="Nairobi")
        cls.other_user = User.objects.create(username="0700023456", phone="0700023456", role=User.Role.EMPLOYER)
        EmployerProfile.objects.create(user=cls.other_user, business_name="Another employer", location="Nairobi")
        cls.worker_user = User.objects.create(username="0700034567", phone="0700034567", first_name="Wanjiru", role=User.Role.WORKER)
        cls.worker = WorkerProfile.objects.create(user=cls.worker_user, location="Nairobi")
        cls.plan = Plan.objects.get(name="Basic")

    def setUp(self):
        self.client.force_authenticate(self.user)

    def job(self):
        today = timezone.localdate()
        return Job.objects.create(employer=self.employer, category=self.category, title="Office cleaners",
                                  location="Nairobi", workers_required=1, pay_amount=1200,
                                  job_date=today + timedelta(days=2), application_deadline=today + timedelta(days=1))

    def paid_draft(self):
        free_job = self.job()
        self.assertEqual(self.client.post(f"/api/employer/jobs/{free_job.pk}/publish/").status_code, 200)
        return self.job()

    def hired_application(self):
        job = self.job()
        job.status = Job.Status.IN_PROGRESS
        job.save()
        application = Application.objects.create(job=job, worker=self.worker, status=Application.Status.ACCEPTED)
        Attendance.objects.create(application=application, date=timezone.localdate(), present=True)
        return application

    def stk_callback(self, payment, result_code=0, amount=None):
        items = [
            {"Name": "Amount", "Value": int(payment.amount) if amount is None else amount},
            {"Name": "MpesaReceiptNumber", "Value": "SANDBOX123"},
            {"Name": "PhoneNumber", "Value": int(payment.phone)},
        ]
        return {"Body": {"stkCallback": {
            "CheckoutRequestID": payment.checkout_id, "MerchantRequestID": payment.merchant_id,
            "ResultCode": result_code, "ResultDesc": "The service request is processed successfully.",
            "CallbackMetadata": {"Item": items},
        }}}

    def post_callback(self, payment, body):
        self.client.force_authenticate(user=None)
        response = self.client.post(f"/api/billing/mpesa/callback/{payment.callback_token}/", body, format="json")
        self.client.force_authenticate(self.user)
        return response

    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-job", "merchant-job"))
    def test_posting_fee_publishes_after_the_callback(self, start):
        job = self.paid_draft()
        target = f"/api/employer/jobs/{job.pk}"
        self.assertEqual(self.client.post(f"{target}/publish/").status_code, 400)
        attempt = self.client.post(f"{target}/payment/", {"phone": "+254 708 374 149"})
        self.assertEqual(attempt.status_code, 202, attempt.data)
        self.assertEqual((attempt.data["amount"], attempt.data["status"]), (100, "pending"))
        payment = MpesaPayment.objects.get(pk=attempt.data["id"])
        self.assertEqual(urlsplit(start.call_args.args[1]).path, f"/api/billing/mpesa/callback/{payment.callback_token}/")
        self.assertEqual(payment.phone, "254708374149")

        again = self.client.post(f"{target}/payment/", {"phone": "0708374149"})
        self.assertEqual(attempt.data["id"], again.data["id"])
        start.assert_called_once()

        self.post_callback(payment, self.stk_callback(payment, amount=1))
        job.refresh_from_db()
        self.assertEqual(job.status, Job.Status.DRAFT)

        self.post_callback(payment, self.stk_callback(payment))
        self.post_callback(payment, self.stk_callback(payment))
        job.refresh_from_db()
        self.assertEqual(job.status, Job.Status.OPEN)
        self.assertEqual(job.posting_fee.status, PostingFee.Status.PAID)
        self.assertEqual(PostingFee.objects.filter(job=job).count(), 1)
        status = self.client.get(f"/api/employer/mpesa/payments/{payment.pk}/")
        self.assertEqual((status.data["status"], status.data["receipt"]), ("succeeded", "SANDBOX123"))

        self.client.force_authenticate(self.other_user)
        self.assertEqual(self.client.get(f"/api/employer/mpesa/payments/{payment.pk}/").status_code, 404)

    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-plan", "merchant-plan"))
    def test_subscription_activates_from_the_callback_and_a_cancelled_prompt_can_be_retried(self, start):
        request = self.client.post(f"/api/employer/subscription/{self.plan.pk}/subscribe/")
        subscription = Subscription.objects.get(pk=request.data["id"])
        url = f"/api/employer/subscriptions/{subscription.pk}/payment/"
        first = self.client.post(url, {"phone": "0708374149"})
        self.assertEqual(first.status_code, 202, first.data)
        payment = MpesaPayment.objects.get(pk=first.data["id"])
        self.post_callback(payment, self.stk_callback(payment, result_code=1032))
        payment.refresh_from_db()
        self.assertEqual(payment.status, MpesaPayment.Status.FAILED)
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, Subscription.Status.PENDING)

        start.return_value = ("checkout-plan-2", "merchant-plan-2")
        second = MpesaPayment.objects.get(pk=self.client.post(url, {"phone": "0708374149"}).data["id"])
        self.assertNotEqual(second.pk, payment.pk)
        self.post_callback(second, self.stk_callback(second))
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, Subscription.Status.ACTIVE)
        self.assertEqual(subscription.expires_on - subscription.started_on, timedelta(days=30))
        self.assertEqual(self.user.notifications.filter(title="Subscription active").count(), 1)

    def test_choosing_another_plan_replaces_an_unpaid_request(self):
        other = Plan.objects.exclude(pk=self.plan.pk).first()
        first = self.client.post(f"/api/employer/subscription/{self.plan.pk}/subscribe/")
        second = self.client.post(f"/api/employer/subscription/{other.pk}/subscribe/")
        self.assertEqual(second.status_code, 201, second.data)
        self.assertEqual(Subscription.objects.get(pk=first.data["id"]).status, Subscription.Status.CANCELLED)
        self.assertEqual(self.client.get("/api/employer/subscription/").data["pending"]["id"], second.data["id"])

    @patch("billing.payments.daraja.query_checkout", return_value={"ResponseCode": "0", "ResultCode": "0"})
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-plan", "merchant-plan"))
    def test_status_check_confirms_a_payment_when_the_callback_never_arrives(self, start, query):
        subscription = Subscription.objects.create(employer=self.employer, plan=self.plan, amount=self.plan.monthly_price)
        payment = self.client.post(f"/api/employer/subscriptions/{subscription.pk}/payment/", {"phone": "0708374149"}).data
        status = self.client.get(f"/api/employer/mpesa/payments/{payment['id']}/")
        self.assertEqual(status.data["status"], "succeeded")
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, Subscription.Status.ACTIVE)

    @patch("billing.payments.daraja.query_checkout", return_value={"ResponseCode": "0", "ResultCode": "4999"})
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-stale", "merchant-1"))
    def test_a_stuck_payment_can_be_replaced_after_two_minutes(self, start, query):
        subscription = Subscription.objects.create(employer=self.employer, plan=self.plan, amount=self.plan.monthly_price)
        url = f"/api/employer/subscriptions/{subscription.pk}/payment/"
        attempt = self.client.post(url, {"phone": "0708374149"}).data
        retry_url = f"/api/employer/mpesa/payments/{attempt['id']}/retry/"
        self.assertEqual(self.client.post(retry_url).status_code, 400)
        MpesaPayment.objects.filter(pk=attempt["id"]).update(created_at=timezone.now() - timedelta(minutes=3))
        released = self.client.post(retry_url)
        self.assertEqual(released.data["status"], MpesaPayment.Status.SUPERSEDED)
        start.return_value = ("checkout-new", "merchant-2")
        retry = self.client.post(url, {"phone": "0712345678"}).data
        self.assertNotEqual(retry["id"], attempt["id"])

    @override_settings(MPESA_CALLBACK_BASE_URL="")
    @patch("billing.payments.daraja.start_checkout")
    def test_missing_callback_address_is_reported(self, start):
        job = self.paid_draft()
        payment = self.client.post(f"/api/employer/jobs/{job.pk}/payment/", {"phone": "0708374149"})
        self.assertEqual(payment.status_code, 400, payment.data)
        self.assertIn("MPESA_CALLBACK_BASE_URL", payment.data["detail"])
        start.assert_not_called()

    @patch("billing.payments.daraja.send_wages", return_value="conversation-1")
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-wage", "merchant-wage"))
    def test_wages_are_collected_then_sent_to_the_worker(self, start, send):
        application = self.hired_application()
        url = f"/api/employer/applications/{application.pk}/wage-payment/"
        too_much = self.client.post(url, {"phone": "0708374149", "amount": "5000"})
        self.assertEqual(too_much.status_code, 400)

        with self.captureOnCommitCallbacks(execute=True):
            attempt = self.client.post(url, {"phone": "0708374149", "amount": "800"})
            self.assertEqual(attempt.status_code, 202, attempt.data)
            payment = MpesaPayment.objects.get(pk=attempt.data["id"])
            self.post_callback(payment, self.stk_callback(payment))
        payment.refresh_from_db()
        self.assertEqual(payment.status, MpesaPayment.Status.SUCCEEDED)
        self.assertEqual(payment.payout_status, MpesaPayment.Payout.SENDING)
        send.assert_called_once()
        self.assertEqual(send.call_args.args[1], "254700034567")
        self.assertEqual(application.payments.count(), 0)

        self.client.force_authenticate(user=None)
        result = {"Result": {"ResultCode": 0, "ResultDesc": "ok", "TransactionID": "PAYOUT123"}}
        response = self.client.post(f"/api/billing/mpesa/payout/{payment.callback_token}/", result, format="json")
        self.assertEqual(response.status_code, 200)
        self.client.post(f"/api/billing/mpesa/payout/{payment.callback_token}/", result, format="json")
        payment.refresh_from_db()
        self.assertEqual((payment.payout_status, payment.payout_receipt), (MpesaPayment.Payout.PAID, "PAYOUT123"))
        self.assertEqual(application.payments.exclude(method="cash").count(), 1)
        wage = application.payments.get()
        self.assertEqual((wage.amount, wage.method, wage.reference), (800, "mpesa", "PAYOUT123"))
        self.assertEqual(self.worker_user.notifications.filter(title="Wages received").count(), 1)

    @patch("billing.payments.daraja.send_wages", side_effect=daraja.DarajaRejected("The initiator information is invalid."))
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-wage", "merchant-wage"))
    def test_a_failed_payout_can_be_retried(self, start, send):
        application = self.hired_application()
        with self.captureOnCommitCallbacks(execute=True):
            attempt = self.client.post(f"/api/employer/applications/{application.pk}/wage-payment/",
                                       {"phone": "0708374149", "amount": "500"})
            payment = MpesaPayment.objects.get(pk=attempt.data["id"])
            self.post_callback(payment, self.stk_callback(payment))
        payment.refresh_from_db()
        self.assertEqual(payment.payout_status, MpesaPayment.Payout.FAILED)
        self.assertIn("initiator", payment.payout_message)
        self.assertEqual(application.payments.count(), 0)

        send.side_effect = None
        retry = self.client.post(f"/api/employer/mpesa/payments/{payment.pk}/payout/")
        self.assertEqual(retry.data["payout_status"], MpesaPayment.Payout.SENDING)
        send.assert_called()

    @patch("billing.payments.daraja.query_checkout", return_value={"ResponseCode": "0", "ResultCode": "0"})
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-late", "merchant-late"))
    def test_a_late_callback_still_adds_the_receipt(self, start, query):
        subscription = Subscription.objects.create(employer=self.employer, plan=self.plan, amount=self.plan.monthly_price)
        created = self.client.post(f"/api/employer/subscriptions/{subscription.pk}/payment/", {"phone": "0708374149"})
        payment = MpesaPayment.objects.get(pk=created.data["id"])
        status = self.client.get(f"/api/employer/mpesa/payments/{payment.pk}/")
        self.assertEqual((status.data["status"], status.data["outcome"], status.data["receipt"]), ("succeeded", "successful", ""))
        self.post_callback(payment, self.stk_callback(payment))
        status = self.client.get(f"/api/employer/mpesa/payments/{payment.pk}/")
        self.assertEqual(status.data["receipt"], "SANDBOX123")

    def wages_being_sent(self):
        """A wage payment whose STK push succeeded and whose transfer to the worker is waiting for M-Pesa."""
        application = self.hired_application()
        url = f"/api/employer/applications/{application.pk}/wage-payment/"
        with self.captureOnCommitCallbacks(execute=True):
            attempt = self.client.post(url, {"phone": "0708374149", "amount": "500"})
            repeat = self.client.post(url, {"phone": "0708374149", "amount": "500"})
            self.assertEqual(attempt.data["id"], repeat.data["id"])
            payment = MpesaPayment.objects.get(pk=attempt.data["id"])
            self.assertEqual(self.client.get(f"/api/employer/mpesa/payments/{payment.pk}/").data["outcome"], "pending")
            self.post_callback(payment, self.stk_callback(payment))
        return application, url, payment

    @patch("billing.payments.daraja.send_wages", return_value="conversation-1")
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-wage", "merchant-wage"))
    @patch("billing.payments.daraja.query_checkout", return_value={"ResponseCode": "0", "ResultCode": "4999"})
    def test_no_new_wage_payment_while_the_last_one_is_still_being_sent(self, query, start, send):
        application, url, payment = self.wages_being_sent()
        start.assert_called_once()
        again = self.client.post(url, {"phone": "0708374149", "amount": "200"})
        self.assertEqual(again.status_code, 400)
        self.assertIn("still being sent", again.data["detail"])
        cash = self.client.post(f"/api/employer/applications/{application.pk}/payments/", {"amount": "800", "method": "cash"}, format="json")
        self.assertEqual(cash.status_code, 400)
        self.assertEqual(MpesaPayment.objects.filter(application=application).count(), 1)

    @patch("billing.payments.daraja.send_wages", return_value="conversation-1")
    @patch("billing.payments.daraja.start_checkout", return_value=("checkout-wage", "merchant-wage"))
    @patch("billing.payments.daraja.query_checkout", return_value={"ResponseCode": "0", "ResultCode": "4999"})
    def test_a_transfer_that_is_never_confirmed_shows_as_failed_and_can_be_sent_again(self, query, start, send):
        application, url, payment = self.wages_being_sent()
        status_url = f"/api/employer/mpesa/payments/{payment.pk}/"
        waiting = self.client.get(status_url).data
        self.assertEqual((waiting["outcome"], waiting["payout_status"]), ("pending", "sending"))

        MpesaPayment.objects.filter(pk=payment.pk).update(payout_started_at=timezone.now() - timedelta(minutes=5))
        timed_out = self.client.get(status_url).data
        self.assertEqual((timed_out["outcome"], timed_out["payout_status"]), ("failed", "failed"))
        self.assertIn("did not confirm", timed_out["payout_message"])
        self.assertEqual(self.client.get("/api/employer/workforce/").data["results"][0]["pay_status"], "failed")

        cash = self.client.post(f"/api/employer/applications/{application.pk}/payments/", {"amount": "1200", "method": "cash"}, format="json")
        self.assertEqual(cash.status_code, 201, cash.data)
        self.assertEqual(self.client.get("/api/employer/workforce/").data["results"][0]["pay_status"], "paid")

        retry = self.client.post(f"/api/employer/mpesa/payments/{payment.pk}/payout/")
        self.assertEqual(retry.data["payout_status"], "sending")
        self.assertEqual(send.call_count, 2)

        self.client.force_authenticate(user=None)
        late = {"Result": {"ResultCode": 0, "ResultDesc": "ok", "TransactionID": "PAYOUT456"}}
        self.client.post(f"/api/billing/mpesa/payout/{payment.callback_token}/", late, format="json")
        self.client.force_authenticate(self.user)
        done = self.client.get(status_url).data
        self.assertEqual((done["outcome"], done["payout_receipt"]), ("successful", "PAYOUT456"))
        self.assertEqual(application.payments.count(), 1)

    def test_dashboards_count_completed_jobs_and_confirmed_payments(self):
        application = self.hired_application()
        employer_stats = self.client.get("/api/employer/dashboard/").data
        self.assertEqual((employer_stats["completed_jobs"], employer_stats["wages_paid"]), (0, 0))
        self.client.post(f"/api/employer/applications/{application.pk}/payments/", {"amount": "1200", "method": "cash"}, format="json")
        self.client.post(f"/api/employer/jobs/{application.job_id}/action/", {"action": "complete"}, format="json")

        employer_stats = self.client.get("/api/employer/dashboard/").data
        self.assertEqual((employer_stats["completed_jobs"], employer_stats["completed_paid"], employer_stats["wages_paid"]), (1, 1, 1200))
        job = self.client.get(f"/api/employer/jobs/{application.job_id}/").data
        self.assertEqual(job["payment_summary"], {"eligible": 1, "paid": 1, "all_paid": True})

        self.client.force_authenticate(self.worker_user)
        worker_stats = self.client.get("/api/worker/dashboard/").data
        self.assertEqual((worker_stats["completed_count"], worker_stats["active_count"], worker_stats["total_paid"]), (1, 0, 1200))
        row = self.client.get("/api/worker/applications/?tab=completed").data["results"][0]
        self.assertEqual((row["attendance_status"], row["pay_status"], row["job"]["payment_summary"]), ("present", "paid", None))

    def test_django_admin_activation_sets_subscription_dates(self):
        subscription = Subscription.objects.create(employer=self.employer, plan=self.plan, amount=self.plan.monthly_price)
        admin = User.objects.create_superuser(username="billing-admin")
        self.client.force_login(admin)
        from django.urls import reverse
        response = self.client.post(reverse("admin:billing_subscription_change", args=[subscription.pk]), {
            "employer": self.employer.pk, "plan": self.plan.pk, "amount": self.plan.monthly_price,
            "status": Subscription.Status.ACTIVE, "started_on": "", "expires_on": "", "_save": "Save",
        }, format="multipart")
        self.assertEqual(response.status_code, 302)
        subscription.refresh_from_db()
        self.assertEqual(subscription.expires_on - subscription.started_on, timedelta(days=30))

    @override_settings(MPESA_CONSUMER_KEY="sample-key", MPESA_CONSUMER_SECRET="sample-secret", MPESA_PASSKEY="sample-passkey")
    @patch("billing.daraja.cache")
    @patch("billing.daraja.urlopen")
    def test_client_uses_sandbox_oauth_and_stk_push(self, request, cache):
        cache.get.return_value = None
        request.side_effect = [
            BytesIO(json.dumps({"access_token": "test-token"}).encode()),
            BytesIO(json.dumps({"ResponseCode": "0", "CheckoutRequestID": "checkout", "MerchantRequestID": "merchant"}).encode()),
        ]
        payment = MpesaPayment(job=self.job(), amount=100, phone="254708374149")
        callback = daraja.public_url("api:mpesa_callback", payment.callback_token)
        self.assertEqual(daraja.start_checkout(payment, callback), ("checkout", "merchant"))
        oauth, checkout = [call.args[0] for call in request.call_args_list]
        self.assertEqual(oauth.full_url, "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials")
        self.assertEqual(checkout.full_url, "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest")
        self.assertEqual(checkout.headers["Authorization"], "Bearer test-token")
        payload = json.loads(checkout.data)
        self.assertEqual((payload["Amount"], payload["PhoneNumber"], payload["CallBackURL"]), (100, payment.phone, callback))
