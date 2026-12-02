import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from accounts.models import User
from .models import Complaint

MEDIA = tempfile.mkdtemp()
DATA = {"advocate_name": "A. Mfano", "subject": "Funds not released", "description": "Made-up test complaint."}


@override_settings(MEDIA_ROOT=MEDIA)
class ComplaintTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        def make(name, role):
            return User.objects.create_user(name, f"{name}@example.com", "x-Pass-2026!", role=role)

        self.client_a = make("clienta", "complainant")
        self.client_b = make("clientb", "complainant")
        self.officer = make("officer", "officer")
        self.inv = make("inv", "investigator")
        self.inv2 = make("inv2", "investigator")
        self.tribunal = make("trib", "tribunal")
        self.act_as(self.client_a)
        self.id = self.client.post("/api/complaints/", DATA).data["id"]
        self.url = f"/api/complaints/{self.id}/"

    def act_as(self, user):
        self.client.force_authenticate(user)

    def upload(self, name="proof.pdf", content=b"%PDF-1.4 test"):
        return self.client.post(self.url + "evidence/", {"file": SimpleUploadedFile(name, content)}, format="multipart")

    def test_login_required(self):
        self.act_as(None)
        self.assertEqual(self.client.get("/api/complaints/").status_code, 401)

    def test_who_can_see_the_complaint(self):
        expected = [(self.client_a, 200), (self.officer, 200), (self.client_b, 404),
                    (self.inv, 404), (self.tribunal, 404)]
        for user, code in expected:
            self.act_as(user)
            self.assertEqual(self.client.get(self.url).status_code, code, user.username)
            self.assertEqual(len(self.client.get("/api/complaints/").data), 1 if code == 200 else 0)

    def test_cannot_choose_status_or_investigator_when_filing(self):
        response = self.client.post("/api/complaints/", {**DATA, "status": "resolved", "investigator": self.inv.id})
        self.assertEqual(response.data["status"], "submitted")
        self.assertIsNone(response.data["investigator"])

    def test_staff_cannot_file_and_nobody_can_delete(self):
        self.act_as(self.officer)
        self.assertEqual(self.client.post("/api/complaints/", DATA).status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 405)

    def test_full_workflow_and_log(self):
        self.assertEqual(self.client.post(self.url + "assign/", {"investigator": self.inv.id}).status_code, 403)
        self.act_as(self.officer)
        self.assertEqual(self.client.post(self.url + "assign/", {"investigator": self.client_b.id}).status_code, 400)
        self.assertEqual(self.client.post(self.url + "assign/", {"investigator": self.inv.id}).data["status"], "assigned")
        self.act_as(self.inv2)
        self.assertEqual(self.client.post(self.url + "status/", {"status": "investigating"}).status_code, 404)
        self.act_as(self.inv)
        self.assertEqual(self.client.post(self.url + "status/", {"status": "resolved"}).status_code, 400)
        self.client.post(self.url + "status/", {"status": "investigating"})
        done = self.client.post(self.url + "status/", {"status": "resolved"})
        self.assertEqual(done.data["status"], "resolved")
        self.assertEqual(len(done.data["activity"]), 4)
        self.assertEqual(self.upload().status_code, 400)

    def test_evidence_is_checked_and_private(self):
        self.assertEqual(self.upload("virus.exe", b"MZ").status_code, 400)
        self.assertEqual(self.upload("fake.pdf", b"not a pdf").status_code, 400)
        self.assertEqual(self.upload("big.pdf", b"%PDF" + b"0" * (5 * 1024 * 1024)).status_code, 400)
        response = self.upload()
        self.assertEqual(response.status_code, 201)
        link = f"/api/evidence/{response.data['evidence'][0]['id']}/download/"
        download = self.client.get(link)
        self.assertEqual(b"".join(download.streaming_content), b"%PDF-1.4 test")
        self.act_as(self.client_b)
        self.assertEqual(self.client.get(link).status_code, 404)
        self.assertEqual(self.upload().status_code, 404)

    def test_investigator_list_is_officer_only(self):
        self.assertEqual(self.client.get("/api/investigators/").status_code, 403)
        self.act_as(self.officer)
        self.assertEqual(len(self.client.get("/api/investigators/").data), 2)
        self.assertEqual(Complaint.objects.count(), 1)
