from django.core.cache import cache
from rest_framework.test import APITestCase

from .models import User

DATA = {"username": "inv9", "email": "inv9@example.com", "first_name": "Ina", "last_name": "Vest",
        "phone": "254700000009", "password": "Tr1al-Pass-2026", "role": "investigator"}


class StaffTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.officer = User.objects.create_user("off", "off@example.com", "x-Pass-2026!", role="officer")
        self.client_user = User.objects.create_user("cli", "cli@example.com", "x-Pass-2026!", role="complainant")

    def test_officer_creates_investigator_and_tribunal(self):
        self.client.force_authenticate(self.officer)
        self.assertEqual(self.client.post("/api/auth/staff/", DATA).status_code, 201)
        self.assertEqual(User.objects.get(username="inv9").role, "investigator")
        other = {**DATA, "username": "tri9", "email": "tri9@example.com", "role": "tribunal"}
        self.assertEqual(self.client.post("/api/auth/staff/", other).status_code, 201)

    def test_cannot_create_officers_or_admins(self):
        self.client.force_authenticate(self.officer)
        for role in ("officer", "complainant", "admin"):
            self.assertEqual(self.client.post("/api/auth/staff/", {**DATA, "role": role}).status_code, 400)
        self.assertEqual(User.objects.count(), 2)

    def test_others_are_refused(self):
        self.assertEqual(self.client.post("/api/auth/staff/", DATA).status_code, 401)
        self.client.force_authenticate(self.client_user)
        self.assertEqual(self.client.post("/api/auth/staff/", DATA).status_code, 403)

    def test_new_staff_can_log_in(self):
        self.client.force_authenticate(self.officer)
        self.client.post("/api/auth/staff/", DATA)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post("/api/auth/login/", {"username": "inv9", "password": DATA["password"]}).status_code, 200)
