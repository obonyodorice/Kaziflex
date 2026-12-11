from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APITestCase

from .models import User, WorkerProfile


def id_photo():
    buffer = BytesIO()
    Image.new("RGB", (40, 25), "white").save(buffer, "PNG")
    return SimpleUploadedFile("id.png", buffer.getvalue(), content_type="image/png")


class WorkerVerificationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(username="0700011111", phone="0700011111", first_name="Juma", role=User.Role.WORKER)
        cls.worker = WorkerProfile.objects.create(user=cls.user, location="Mombasa")
        cls.admin = User.objects.create_superuser(username="boss", phone="0700099999")

    def upload(self, number="12345678"):
        self.client.force_authenticate(self.user)
        response = self.client.patch("/api/profile/", {"id_number": number, "id_photo": id_photo()}, format="multipart")
        self.worker.refresh_from_db()
        self.addCleanup(self.worker.id_photo.delete, save=False)
        return response

    def test_id_number_alone_does_not_start_verification(self):
        self.client.force_authenticate(self.user)
        response = self.client.patch("/api/profile/", {"id_number": "12345678"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((response.data["id_status"], response.data["has_id_photo"]), ("none", False))
        self.assertNotIn("id_photo", response.data)

    def test_bad_id_numbers_are_refused(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.patch("/api/profile/", {"id_number": "ABC123"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch("/api/profile/", {"id_photo": id_photo()}, format="multipart").status_code, 400)

    def test_photo_goes_to_review_and_admin_approval_verifies_the_worker(self):
        response = self.upload()
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((self.worker.id_status, bool(self.worker.id_photo)), ("pending", True))
        self.assertFalse(self.user.is_verified)
        self.assertEqual(self.admin.notifications.filter(title="New ID to review").count(), 1)

        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(f"/api/admin/users/{self.user.pk}/id-photo/").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(f"/api/admin/users/{self.user.pk}/id-photo/").status_code, 200)
        done = self.client.post(f"/api/admin/users/{self.user.pk}/action/", {"action": "verify"}, format="json")
        self.assertEqual(done.status_code, 200, done.data)
        self.user.refresh_from_db()
        self.worker.refresh_from_db()
        self.assertTrue(self.user.is_verified)
        self.assertEqual(self.worker.id_status, "approved")

        self.client.force_authenticate(self.user)
        locked = self.client.patch("/api/profile/", {"id_number": "87654321"}, format="json")
        self.assertEqual(locked.status_code, 400)

    def test_admin_cannot_verify_a_worker_who_sent_no_photo(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/admin/users/{self.user.pk}/action/", {"action": "verify"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_rejected_id_tells_the_worker_why(self):
        self.upload()
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/admin/users/{self.user.pk}/action/",
                                    {"action": "reject_id", "note": "The photo is blurry."}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.worker.refresh_from_db()
        self.assertEqual((self.worker.id_status, self.worker.id_note), ("rejected", "The photo is blurry."))
        self.assertEqual(self.user.notifications.filter(title="ID not accepted").count(), 1)
