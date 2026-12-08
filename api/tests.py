from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from billing.models import Plan
from core.models import Category


class ApiFlowTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Cleaning", slug="cleaning")

    def register(self, role, phone, **extra):
        payload = {"full_name": "Test User", "phone": phone, "location": "Nairobi",
                   "password": "Strong-pass-123", "password2": "Strong-pass-123", **extra}
        response = self.client.post(f"/api/auth/register/{role}/", payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["token"]

    def as_user(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

    def test_full_flow(self):
        today = timezone.localdate().isoformat()
        employer_token = self.register("employer", "0712345678", business_name="Mombasa Cleaners")
        worker_token = self.register("worker", "0722345678")

        self.as_user(employer_token)
        response = self.client.post("/api/employer/jobs/", {
            "title": "Office cleaners", "category": self.category.pk, "description": "Clean the office.",
            "location": "Nyali, Mombasa", "workers_required": 1, "pay_amount": "1000", "pay_basis": "daily",
            "working_hours": "8:00 AM - 5:00 PM", "job_date": today, "application_deadline": today}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        job_id = response.data["id"]
        self.assertEqual(response.data["status"], "draft")
        self.assertEqual(self.client.get(f"/api/employer/jobs/{job_id}/fee/").data["amount"], 0)
        self.assertEqual(self.client.post(f"/api/employer/jobs/{job_id}/publish/").data["status"], "open")

        self.client.credentials()
        self.assertEqual(self.client.get("/api/jobs/").data["count"], 1)
        self.as_user(employer_token)
        bad = self.client.post("/api/employer/jobs/", {
            "title": "Old", "category": self.category.pk, "description": "x", "location": "x", "workers_required": 1,
            "pay_amount": "500", "pay_basis": "daily", "working_hours": "x", "job_date": "2020-01-01",
            "application_deadline": "2020-01-01"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("job_date", bad.data)

        self.as_user(worker_token)
        applied = self.client.post(f"/api/jobs/{job_id}/apply/", {"note": "I can start today"}, format="json")
        self.assertEqual(applied.status_code, 201, applied.data)
        application_id = applied.data["id"]
        again = self.client.post(f"/api/jobs/{job_id}/apply/", {}, format="json")
        self.assertEqual(again.status_code, 400)
        self.assertIn("already applied", again.data["detail"])

        # roles are enforced
        self.assertEqual(self.client.get("/api/employer/dashboard/").status_code, 403)
        self.client.credentials()
        self.assertEqual(self.client.get("/api/worker/dashboard/").status_code, 401)

        self.as_user(employer_token)
        accepted = self.client.post(f"/api/employer/applications/{application_id}/decide/", {"decision": "accept"}, format="json")
        self.assertEqual(accepted.data["status"], "accepted")
        self.assertEqual(self.client.get(f"/api/employer/jobs/{job_id}/").data["status"], "full")
        self.client.post(f"/api/employer/jobs/{job_id}/action/", {"action": "start"}, format="json")
        mark = self.client.post(f"/api/employer/applications/{application_id}/attendance/", {"date": today, "present": True}, format="json")
        self.assertEqual(mark.status_code, 200, mark.data)
        money = self.client.get(f"/api/employer/applications/{application_id}/payments/").data["money"]
        self.assertEqual(money["earned"], 1000)
        paid = self.client.post(f"/api/employer/applications/{application_id}/payments/",
                                {"amount": "600", "method": "mpesa", "reference": "QWE123RTY4"}, format="json")
        self.assertEqual(paid.status_code, 201, paid.data)
        too_much = self.client.post(f"/api/employer/applications/{application_id}/payments/", {"amount": "500", "method": "cash"}, format="json")
        self.assertEqual(too_much.status_code, 400)

        card = self.client.get(f"/api/employer/jobs/{job_id}/").data
        self.assertIn(card["status_style"], ("success", "warning", "danger", "primary", "secondary", "dark", "info"))
        self.assertEqual(card["pay_basis_display"], "per day")
        attendance = self.client.get("/api/employer/attendance/").data
        self.assertEqual(attendance["job"]["id"], job_id)
        self.assertEqual(attendance["results"][0]["attendance"][0]["present"], True)
        workforce = self.client.get("/api/employer/workforce/").data
        self.assertEqual(workforce["results"][0]["payments"][0]["method_display"], "M-Pesa")
        self.assertEqual(self.client.get(f"/api/employer/applications/{application_id}/payments/").data["job_title"], "Office cleaners")

        self.client.post(f"/api/employer/jobs/{job_id}/action/", {"action": "complete"}, format="json")
        self.assertEqual(self.client.get(f"/api/employer/applications/{application_id}/rate/").data["rated_name"], "Test User")
        self.assertEqual(self.client.post(f"/api/employer/applications/{application_id}/rate/", {"score": 5}, format="json").status_code, 201)
        self.assertEqual(self.client.get(f"/api/employer/applications/{application_id}/rate/").status_code, 400)   # already rated
        self.as_user(worker_token)
        self.assertEqual(self.client.post(f"/api/worker/applications/{application_id}/rate/", {"score": 4, "comment": "Paid on time"}, format="json").status_code, 201)
        self.assertEqual(self.client.get("/api/worker/applications/?tab=completed").data["tabs"][3]["count"], 1)
        self.assertGreater(self.client.get("/api/notifications/").data["unread"], 0)

    def test_login_with_any_phone_format(self):
        self.register("worker", "0733345678")
        response = self.client.post("/api/auth/login/", {"phone": "+254 733 345 678", "password": "Strong-pass-123"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["role"], "worker")
        wrong = self.client.post("/api/auth/login/", {"phone": "0733345678", "password": "nope"}, format="json")
        self.assertEqual(wrong.status_code, 400)


class AdminPortalTests(APITestCase):

    def setUp(self):
        self.category = Category.objects.create(name="Cleaning", slug="cleaning")
        self.admin = User.objects.create_user(username="boss", phone="0700000001", password="Strong-pass-123", role="admin")

    def register(self, role, phone, **extra):
        payload = {"full_name": "Test User", "phone": phone, "location": "Nairobi",
                   "password": "Strong-pass-123", "password2": "Strong-pass-123", **extra}
        response = self.client.post(f"/api/auth/register/{role}/", payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def as_user(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

    def test_admin_flow(self):
        today = timezone.localdate().isoformat()
        employer = self.register("employer", "0712345678", business_name="Mombasa Cleaners")
        worker = self.register("worker", "0722345678")
        self.as_user(employer["token"])
        job_id = self.client.post("/api/employer/jobs/", {
            "title": "Office cleaners", "category": self.category.pk, "description": "Clean the office.",
            "location": "Nyali, Mombasa", "workers_required": 1, "pay_amount": "1000", "pay_basis": "daily",
            "working_hours": "8:00 AM - 5:00 PM", "job_date": today, "application_deadline": today}, format="json").data["id"]
        self.client.post(f"/api/employer/jobs/{job_id}/publish/")
        plan = Plan.objects.create(name="Starter", monthly_price=1000, included_jobs=5)
        subscription_id = self.client.post(f"/api/employer/subscription/{plan.pk}/subscribe/").data["id"]
        self.as_user(worker["token"])
        complaint_id = self.client.post("/api/complaints/", {"subject": "Late payment", "description": "Not paid yet."}, format="json").data["id"]

        self.assertEqual(self.client.get("/api/admin/dashboard/").status_code, 403)
        self.client.credentials()
        self.assertEqual(self.client.get("/api/admin/dashboard/").status_code, 401)
        login = self.client.post("/api/auth/login/", {"phone": "boss", "password": "Strong-pass-123"}, format="json")
        self.assertEqual(login.status_code, 200, login.data)
        self.as_user(login.data["token"])

        dashboard = self.client.get("/api/admin/dashboard/")
        self.assertEqual(dashboard.status_code, 200, dashboard.data)
        self.assertEqual((dashboard.data["worker_count"], dashboard.data["employer_count"]), (1, 1))
        self.assertEqual(dashboard.data["pending_subscriptions"], 1)
        self.assertEqual(dashboard.data["open_complaints"], 1)

        users = self.client.get("/api/admin/users/", {"role": "worker"}).data["results"]
        self.assertEqual(len(users), 1)
        verified = self.client.post(f"/api/admin/users/{worker['user']['id']}/action/", {"action": "verify"}, format="json")
        self.assertTrue(verified.data["is_verified"])
        self.assertEqual(self.client.post(f"/api/admin/users/{self.admin.pk}/action/", {"action": "suspend"}, format="json").status_code, 400)

        flagged = self.client.post(f"/api/admin/jobs/{job_id}/moderate/", {"action": "flag", "note": "Please check the pay"}, format="json")
        self.assertEqual(flagged.data["moderation"], "flagged")
        self.client.credentials()
        self.assertEqual(self.client.get("/api/jobs/").data["count"], 0)
        self.as_user(login.data["token"])
        self.assertEqual(self.client.post(f"/api/admin/jobs/{job_id}/moderate/", {"action": "approve"}, format="json").data["moderation"], "approved")
        self.assertEqual(len(self.client.get("/api/admin/jobs/", {"moderation": "approved"}).data["results"]), 1)

        active = self.client.post(f"/api/admin/subscriptions/{subscription_id}/action/", {"action": "activate"}, format="json")
        self.assertEqual(active.data["status"], "active")
        self.assertEqual(self.client.post(f"/api/admin/subscriptions/{subscription_id}/action/", {"action": "activate"}, format="json").status_code, 400)
        resolved = self.client.post(f"/api/admin/complaints/{complaint_id}/update/", {"status": "resolved", "admin_notes": "Spoke to the employer."}, format="json")
        self.assertEqual(resolved.data["status"], "resolved")
        self.assertIsNotNone(resolved.data["resolved_at"])
        self.assertEqual(self.client.get("/api/admin/complaints/", {"status": "resolved"}).data["results"][0]["filed_by"]["name"], "Test User")

        self.as_user(worker["token"])
        titles = [n["title"] for n in self.client.get("/api/notifications/").data["results"]]
        self.assertIn("Account verified", titles)
        self.assertIn("Complaint update", titles)
        self.as_user(employer["token"])
        titles = [n["title"] for n in self.client.get("/api/notifications/").data["results"]]
        self.assertIn("Your job needs attention", titles)
        self.assertIn("Subscription active", titles)
