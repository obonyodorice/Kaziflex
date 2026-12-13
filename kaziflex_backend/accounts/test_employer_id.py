import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import EmployerProfile, User


@override_settings(PRIVATE_MEDIA_ROOT=tempfile.mkdtemp())
class EmployerIdTests(APITestCase):
    def test_both_employer_types_are_verified_by_id(self):
        admin = User.objects.create_user("admin1", phone="0799999999", role=User.Role.ADMIN)
        for number, kind in enumerate(EmployerProfile.Type.values):
            user = User.objects.create_user(f"e{number}", phone=f"071000000{number}", role=User.Role.EMPLOYER)
            EmployerProfile.objects.create(user=user, employer_type=kind, business_name="Acme", location="Kajiado")
            action = f"/api/admin/users/{user.pk}/action/"
            self.client.force_authenticate(admin)
            self.assertEqual(self.client.post(action, {"action": "verify"}).status_code, 400)  # no ID yet

            image = BytesIO()
            Image.new("RGB", (10, 10)).save(image, "PNG")
            self.client.force_authenticate(user)
            response = self.client.patch("/api/profile/", {
                "id_number": f"1234567{number}", "id_photo": SimpleUploadedFile("id.png", image.getvalue(), "image/png"),
            }, format="multipart")
            self.assertEqual(response.data["id_status"], "pending", response.data)

            self.client.force_authenticate(admin)
            self.assertEqual(self.client.get(f"/api/admin/users/{user.pk}/id-photo/").status_code, 200)
            self.assertTrue(self.client.post(action, {"action": "verify"}).data["is_verified"])
