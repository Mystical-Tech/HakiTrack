from unittest import mock

from django.test import override_settings
from rest_framework.test import APITestCase

from accounts.models import User
from complaints.models import Complaint
from . import daraja
from .models import Payment

SECRET = "test-secret"


def callback(checkout_id, code=0, amount=100, receipt="ABC123XYZ"):
    body = {"CheckoutRequestID": checkout_id, "MerchantRequestID": "m1", "ResultCode": code, "ResultDesc": "done"}
    if code == 0:
        body["CallbackMetadata"] = {"Item": [{"Name": "Amount", "Value": amount}, {"Name": "MpesaReceiptNumber", "Value": receipt}]}
    return {"Body": {"stkCallback": body}}


@override_settings(MPESA_CALLBACK_SECRET=SECRET)
class PaymentTests(APITestCase):
    def setUp(self):
        def make(n, role, phone=""):
            return User.objects.create_user(n, f"{n}@example.com", "x-Pass-2026!", role=role, phone=phone)
        self.a = make("a", "complainant", "254700000001")
        self.b = make("b", "complainant", "254700000002")
        self.officer = make("o", "officer")
        self.complaint = Complaint.objects.create(complainant=self.a, advocate_name="X", subject="S", description="D")
        self.url = f"/api/complaints/{self.complaint.id}/pay/"
        self.hook = f"/api/mpesa/callback/{SECRET}/"
        self.client.force_authenticate(self.a)

    def pay(self):
        with mock.patch.object(daraja, "stk_push", return_value=("m1", "ws_CO_1")) as push:
            return self.client.post(self.url, {"amount": 1}), push

    def test_amount_comes_from_server_and_uses_account_phone(self):
        response, push = self.pay()
        self.assertEqual(response.status_code, 201)
        push.assert_called_once_with("254700000001", 100, self.complaint.reference)
        self.assertEqual(Payment.objects.get().amount, 100)

    def test_only_owner_complainant_can_pay(self):
        for user, code in [(self.b, 404), (self.officer, 403)]:
            self.client.force_authenticate(user)
            self.assertEqual(self.pay()[0].status_code, code)
        self.assertEqual(Payment.objects.count(), 0)

    def test_second_payment_blocked_while_pending(self):
        self.pay()
        self.assertEqual(self.pay()[0].status_code, 400)

    def test_safaricom_error_is_reported(self):
        with mock.patch.object(daraja, "stk_push", side_effect=daraja.DarajaError("M-Pesa did not respond.")):
            response = self.client.post(self.url)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_success_callback_marks_paid_once_and_logs(self):
        self.pay()
        self.client.force_authenticate(None)
        self.client.post(self.hook, callback("ws_CO_1"), format="json")
        self.client.post(self.hook, callback("ws_CO_1", receipt="OTHER"), format="json")
        payment = Payment.objects.get()
        self.assertEqual((payment.status, payment.mpesa_receipt), ("success", "ABC123XYZ"))
        self.assertEqual(self.complaint.activity.count(), 1)

    def test_cancelled_and_wrong_amount_do_not_count_as_paid(self):
        self.pay()
        self.client.post(self.hook, callback("ws_CO_1", code=1032), format="json")
        self.assertEqual(Payment.objects.get().status, "failed")
        Payment.objects.all().delete()
        self.pay()
        self.client.post(self.hook, callback("ws_CO_1", amount=1), format="json")
        self.assertEqual(Payment.objects.get().status, "failed")

    def test_callback_rejects_wrong_secret_and_garbage(self):
        self.pay()
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post("/api/mpesa/callback/wrong/", callback("ws_CO_1"), format="json").status_code, 404)
        self.assertEqual(self.client.post(self.hook, {"nonsense": 1}, format="json").status_code, 200)
        self.assertEqual(Payment.objects.get().status, "pending")

    def test_status_is_private(self):
        self.pay()
        pid = Payment.objects.get().id
        self.assertEqual(self.client.get(f"/api/payments/{pid}/").status_code, 200)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get(f"/api/payments/{pid}/").status_code, 404)
