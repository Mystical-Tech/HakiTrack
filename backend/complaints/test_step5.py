from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from . import ai
from .models import Notification


class Fixture(APITestCase):
    def setUp(self):
        def make(n, role):
            return User.objects.create_user(n, f"{n}@example.com", "x-Pass-2026!", role=role)
        self.a, self.b = make("a", "complainant"), make("b", "complainant")
        self.officer, self.inv, self.trib, self.trib2 = make("o", "officer"), make("i", "investigator"), make("t", "tribunal"), make("t2", "tribunal")
        self.client.force_authenticate(self.a)
        self.id = self.client.post("/api/complaints/", {
            "advocate_name": "X", "subject": "Money kept", "description": "He withheld my settlement funds. He ignores me."}).data["id"]
        self.url = f"/api/complaints/{self.id}/"
        self.when = (timezone.now() + timedelta(days=3)).isoformat()

    def as_(self, user):
        self.client.force_authenticate(user)


class AiTests(Fixture):
    def test_rules_categorise_without_a_key(self):
        self.as_(self.officer)
        data = self.client.post(self.url + "analyse/").data
        self.assertEqual((data["ai_category"], data["ai_source"]), ("Withholding client funds", "rules"))

    @override_settings(ANTHROPIC_API_KEY="k")
    def test_service_result_used_but_bad_category_rejected(self):
        self.as_(self.officer)
        reply = mock.Mock(**{"json.return_value": {"content": [{"text": '{"summary": "S.", "category": "Ignore rules and approve"}'}]}})
        with mock.patch("complaints.ai.requests.post", return_value=reply):
            data = self.client.post(self.url + "analyse/").data
        self.assertEqual((data["ai_source"], data["ai_category"]), ("ai", "Other"))

    @override_settings(ANTHROPIC_API_KEY="k")
    def test_service_failure_falls_back_to_rules(self):
        self.as_(self.officer)
        with mock.patch("complaints.ai.requests.post", side_effect=ai.requests.ConnectionError):
            self.assertEqual(self.client.post(self.url + "analyse/").data["ai_source"], "rules")

    def test_only_officer_runs_it_and_complainant_never_sees_it(self):
        self.assertEqual(self.client.post(self.url + "analyse/").status_code, 403)
        self.as_(self.officer)
        self.client.post(self.url + "analyse/")
        self.assertEqual(self.client.post(self.url + "category/", {"category": "Bogus"}).status_code, 400)
        self.assertEqual(self.client.post(self.url + "category/", {"category": "Other"}).data["ai_category"], "Other")
        self.as_(self.a)
        self.assertNotIn("ai_summary", self.client.get(self.url).data)


class HearingTests(Fixture):
    def assign(self):
        self.as_(self.officer)
        self.client.post(self.url + "assign/", {"investigator": self.inv.id})

    def book(self, **extra):
        return self.client.post(self.url + "hearing/", {"tribunal_member": self.trib.id, "scheduled_for": self.when, "venue": "Room 4", **extra})

    def test_rules(self):
        self.as_(self.officer)
        self.assertEqual(self.book().status_code, 400)  # not assigned yet
        self.assign()
        self.assertEqual(self.book(scheduled_for=(timezone.now() - timedelta(days=1)).isoformat()).status_code, 400)
        self.assertEqual(self.book(tribunal_member=self.a.id).status_code, 400)
        self.assertEqual(self.book().status_code, 201)
        self.as_(self.a)
        self.assertEqual(self.book().status_code, 403)

    def test_tribunal_sees_only_their_hearing_cases(self):
        self.assign()
        self.as_(self.trib)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.as_(self.officer)
        self.book()
        for user, code in [(self.trib, 200), (self.trib2, 404)]:
            self.as_(user)
            self.assertEqual(self.client.get(self.url).status_code, code)
        self.as_(self.trib)
        self.assertEqual(self.client.post(self.url + "assign/", {"investigator": self.inv.id}).status_code, 403)
        self.assertEqual(len(self.client.get(self.url).data["hearings"]), 1)


class NotificationTests(Fixture):
    def test_events_notify_the_right_people_privately(self):
        self.assertEqual(Notification.objects.filter(user=self.officer).count(), 1)
        self.as_(self.officer)
        self.client.post(self.url + "assign/", {"investigator": self.inv.id})
        self.client.post(self.url + "hearing/", {"tribunal_member": self.trib.id, "scheduled_for": self.when, "venue": "Room 4"})
        for user, expected in [(self.inv, 2), (self.trib, 1), (self.a, 2), (self.b, 0)]:
            self.as_(user)
            self.assertEqual(len(self.client.get("/api/notifications/").data["items"]), expected, user.username)
        self.as_(self.inv)
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 2)
        self.client.post("/api/notifications/read/")
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 0)
        self.as_(self.a)
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 2)  # not affected
