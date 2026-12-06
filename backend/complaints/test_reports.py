from rest_framework.test import APITestCase

from accounts.models import User
from complaints.models import Complaint
from payments.models import Payment


class ReportTests(APITestCase):
    def setUp(self):
        def make(n, role):
            return User.objects.create_user(n, f"{n}@example.com", "x-Pass-2026!", role=role)
        self.client_user, self.officer, self.inv = make("c", "complainant"), make("o", "officer"), make("i", "investigator")
        new = lambda **kw: Complaint.objects.create(complainant=self.client_user, advocate_name="X", subject="S", description="D", **kw)
        new()
        new(status="assigned", investigator=self.inv, ai_category="Other")
        done = new(status="resolved", investigator=self.inv, ai_category="Other")
        Payment.objects.create(complaint=done, user=self.client_user, phone="254700000001", amount=100, status="success",
                               checkout_request_id="a", merchant_request_id="m")
        Payment.objects.create(complaint=done, user=self.client_user, phone="254700000001", amount=100, status="failed",
                               checkout_request_id="b", merchant_request_id="m")

    def test_officer_numbers(self):
        self.client.force_authenticate(self.officer)
        data = self.client.get("/api/reports/").data
        self.assertEqual((data["total"], data["pending"], data["unassigned"]), (3, 2, 1))
        self.assertEqual(data["by_category"], {"Not analysed": 1, "Other": 2})
        self.assertEqual(data["workload"], [{"name": "i", "open": 1, "resolved": 1}])
        self.assertEqual(data["payments"], {"count": 1, "total": 100})

    def test_nobody_else_can_read_reports(self):
        for user in (self.client_user, self.inv):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get("/api/reports/").status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/reports/").status_code, 401)
