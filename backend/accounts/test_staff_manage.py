from django.core.cache import cache
from rest_framework.test import APITestCase

from complaints.models import Complaint
from .models import User


class StaffManageTests(APITestCase):
    def setUp(self):
        cache.clear()
        make = lambda n, r, **kw: User.objects.create_user(n, f"{n}@example.com", "x-Pass-2026!", role=r, **kw)
        self.officer, self.cli = make("off", "officer"), make("cli", "complainant")
        self.inv, self.busy, self.trib = make("inv", "investigator"), make("busy", "investigator"), make("trib", "tribunal")
        Complaint.objects.create(complainant=self.cli, investigator=self.busy, advocate_name="X", subject="S", description="D")
        self.client.force_authenticate(self.officer)

    def test_list_shows_only_staff(self):
        names = {u["username"] for u in self.client.get("/api/auth/staff/").data}
        self.assertEqual(names, {"inv", "busy", "trib"})

    def test_edit_details_but_not_role_or_username(self):
        r = self.client.patch(f"/api/auth/staff/{self.inv.id}/", {"first_name": "Ina", "phone": "254700000077", "role": "officer", "username": "x"})
        self.assertEqual(r.status_code, 200)
        self.inv.refresh_from_db()
        self.assertEqual((self.inv.first_name, self.inv.phone, self.inv.role, self.inv.username), ("Ina", "254700000077", "investigator", "inv"))
        self.assertEqual(self.client.patch(f"/api/auth/staff/{self.inv.id}/", {"phone": "0700"}).status_code, 400)
        self.assertEqual(self.client.patch(f"/api/auth/staff/{self.inv.id}/", {"email": "TRIB@example.com"}).status_code, 400)

    def test_password_reset_works(self):
        self.client.patch(f"/api/auth/staff/{self.inv.id}/", {"password": "Fresh-Pass-2026"})
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post("/api/auth/login/", {"username": "inv", "password": "Fresh-Pass-2026"}).status_code, 200)

    def test_cannot_touch_officers_or_complainants(self):
        for user in (self.officer, self.cli):
            self.assertEqual(self.client.patch(f"/api/auth/staff/{user.id}/", {"first_name": "Z"}).status_code, 404)
            self.assertEqual(self.client.delete(f"/api/auth/staff/{user.id}/").status_code, 404)
        self.assertEqual(User.objects.count(), 5)

    def test_remove_deletes_if_unused_and_deactivates_if_used(self):
        self.assertEqual(self.client.delete(f"/api/auth/staff/{self.inv.id}/").data, {"removed": True})
        self.assertFalse(User.objects.filter(pk=self.inv.pk).exists())
        self.assertEqual(self.client.delete(f"/api/auth/staff/{self.busy.id}/").data, {"removed": False, "deactivated": True})
        self.busy.refresh_from_db()
        self.assertFalse(self.busy.is_active)
        self.assertEqual(Complaint.objects.get().investigator_id, self.busy.id)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post("/api/auth/login/", {"username": "busy", "password": "x-Pass-2026!"}).status_code, 401)

    def test_only_officers(self):
        for user in (self.cli, self.inv):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get("/api/auth/staff/").status_code, 403)
            self.assertEqual(self.client.delete(f"/api/auth/staff/{self.trib.id}/").status_code, 403)
