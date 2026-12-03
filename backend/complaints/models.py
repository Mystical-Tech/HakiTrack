import uuid
from pathlib import Path

from django.conf import settings
from django.db import models


class Complaint(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        ASSIGNED = "assigned", "Assigned"
        INVESTIGATING = "investigating", "Under investigation"
        RESOLVED = "resolved", "Resolved"

    complainant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="complaints")
    investigator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assigned_complaints",
        null=True, blank=True,
    )
    advocate_name = models.CharField(max_length=150)
    firm_name = models.CharField(max_length=150, blank=True)
    subject = models.CharField(max_length=200)
    description = models.TextField(max_length=5000)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    # Filled in later by the AI step.
    ai_summary = models.TextField(blank=True)
    ai_category = models.CharField(max_length=100, blank=True)
    ai_source = models.CharField(max_length=10, blank=True)  # "ai" or "rules"
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def reference(self):
        return f"HT-{self.created_at.year}-{self.pk:04d}"

    def __str__(self):
        return f"{self.reference}: {self.subject}"


def evidence_path(instance, filename):
    # Random name on disk, so a user's filename can never choose where a file lands.
    return f"evidence/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class Evidence(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="evidence")
    file = models.FileField(upload_to=evidence_path)
    original_name = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at"]


class ActivityLog(models.Model):
    """Accountability: who did what to a complaint, and when."""

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="activity")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class Hearing(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="hearings")
    tribunal_member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="hearings")
    scheduled_for = models.DateTimeField()
    venue = models.CharField(max_length=150)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["scheduled_for"]


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, null=True, blank=True)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
