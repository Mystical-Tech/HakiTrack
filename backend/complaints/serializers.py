from pathlib import Path

from rest_framework import serializers

from accounts.models import User
from .models import ActivityLog, Complaint, Evidence

MAX_BYTES = 5 * 1024 * 1024
# Allowed extension -> the bytes such a file really starts with.
SIGNATURES = {
    ".pdf": b"%PDF",
    ".png": b"\x89PNG",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".docx": b"PK",
}


def display_name(user):
    return user.get_full_name() or user.username


class EvidenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evidence
        fields = ["id", "original_name", "uploaded_at"]


class EvidenceUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, file):
        signature = SIGNATURES.get(Path(file.name).suffix.lower())
        if signature is None:
            raise serializers.ValidationError("Only PDF, PNG, JPG or DOCX files are allowed.")
        if file.size > MAX_BYTES:
            raise serializers.ValidationError("The file must be 5 MB or smaller.")
        start = file.read(len(signature))
        file.seek(0)
        if start != signature:
            raise serializers.ValidationError("The file content does not match its extension.")
        return file


class ActivitySerializer(serializers.ModelSerializer):
    actor = serializers.SerializerMethodField()

    class Meta:
        model = ActivityLog
        fields = ["id", "actor", "action", "created_at"]

    def get_actor(self, log):
        return display_name(log.actor)


class ComplaintSerializer(serializers.ModelSerializer):
    reference = serializers.ReadOnlyField()
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    complainant_name = serializers.SerializerMethodField()
    investigator_name = serializers.SerializerMethodField()

    class Meta:
        model = Complaint
        fields = [
            "id", "reference", "advocate_name", "firm_name", "subject", "description",
            "status", "status_label", "complainant_name", "investigator", "investigator_name", "created_at",
        ]
        # A client cannot set these, even by sending them by hand.
        read_only_fields = ["status", "investigator", "created_at"]

    def get_complainant_name(self, complaint):
        return display_name(complaint.complainant)

    def get_investigator_name(self, complaint):
        return display_name(complaint.investigator) if complaint.investigator else None


class ComplaintDetailSerializer(ComplaintSerializer):
    evidence = EvidenceSerializer(many=True, read_only=True)
    activity = ActivitySerializer(many=True, read_only=True)

    class Meta(ComplaintSerializer.Meta):
        fields = ComplaintSerializer.Meta.fields + ["evidence", "activity"]


class AssignSerializer(serializers.Serializer):
    investigator = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.INVESTIGATOR, is_active=True)
    )
