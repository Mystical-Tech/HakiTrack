from django.core.cache import cache
from rest_framework.test import APITestCase

from .models import User

DATA = {
    "username": "wanjiku", "email": "wanjiku@example.com", "first_name": "Jane",
    "last_name": "Wanjiku", "phone": "254712345678", "password": "Tr1al-Pass-2026",
}


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()

    def register(self, **changes):
        return self.client.post("/api/auth/register/", {**DATA, **changes})

    def login(self, password=DATA["password"]):
        return self.client.post("/api/auth/login/", {"username": "wanjiku", "password": password})

    def test_register_hides_and_hashes_password(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        self.assertNotEqual(User.objects.get().password, DATA["password"])

    def test_cannot_self_register_as_staff(self):
        self.register(role="officer", is_staff=True)
        user = User.objects.get()
        self.assertEqual(user.role, "complainant")
        self.assertFalse(user.is_staff)

    def test_rejects_weak_password_bad_phone_duplicate_email(self):
        self.assertEqual(self.register(password="123").status_code, 400)
        self.assertEqual(self.register(phone="0712345678").status_code, 400)
        self.register()
        self.assertEqual(self.register(username="other", email="WANJIKU@example.com").status_code, 400)

    def test_login_me_logout(self):
        self.register()
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        self.assertEqual(self.login("wrong").status_code, 401)
        tokens = self.login().data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/auth/me/").data["role"], "complainant")
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": tokens["refresh"]}).status_code, 204)
        self.assertEqual(self.client.post("/api/auth/refresh/", {"refresh": tokens["refresh"]}).status_code, 401)

    def test_login_is_rate_limited(self):
        codes = [self.login("wrong").status_code for _ in range(6)]
        self.assertEqual(codes[-1], 429)
