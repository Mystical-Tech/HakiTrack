from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from .models import ActivityLog, Complaint, Evidence
from .serializers import (
    AssignSerializer, ComplaintDetailSerializer, ComplaintSerializer,
    EvidenceUploadSerializer, display_name,
)

Status = Complaint.Status
# An investigator moves a case forward one step at a time.
NEXT_STATUS = {Status.ASSIGNED: Status.INVESTIGATING, Status.INVESTIGATING: Status.RESOLVED}


def visible_to(user):
    """THE security rule: which complaints may this user see? Everything uses it."""
    complaints = Complaint.objects.select_related("complainant", "investigator")
    if user.role == User.Role.OFFICER:
        return complaints
    if user.role == User.Role.INVESTIGATOR:
        return complaints.filter(investigator=user)
    if user.role == User.Role.COMPLAINANT:
        return complaints.filter(complainant=user)
    return complaints.none()  # tribunal members: added with hearings


def log(complaint, actor, text):
    ActivityLog.objects.create(complaint=complaint, actor=actor, action=text)


class ComplaintViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                       mixins.CreateModelMixin, viewsets.GenericViewSet):
    # No update or delete: a filed complaint stays on record.

    def get_queryset(self):
        return visible_to(self.request.user)

    def get_serializer_class(self):
        return ComplaintDetailSerializer if self.action == "retrieve" else ComplaintSerializer

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.COMPLAINANT:
            raise PermissionDenied("Only complainants can file a complaint.")
        complaint = serializer.save(complainant=self.request.user)
        log(complaint, self.request.user, "Filed the complaint")

    def detail_response(self, complaint, code=status.HTTP_200_OK):
        return Response(ComplaintDetailSerializer(complaint).data, status=code)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        complaint = self.get_object()  # 404 if this user may not see it
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Only a Commission Officer can assign cases.")
        if complaint.status == Status.RESOLVED:
            raise ValidationError({"detail": "This case is already resolved."})
        data = AssignSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        complaint.investigator = data.validated_data["investigator"]
        if complaint.status == Status.SUBMITTED:
            complaint.status = Status.ASSIGNED
        complaint.save()
        log(complaint, request.user, f"Assigned to {display_name(complaint.investigator)}")
        return self.detail_response(complaint)

    @action(detail=True, methods=["post"], url_path="status")
    def change_status(self, request, pk=None):
        complaint = self.get_object()
        if request.user.role != User.Role.INVESTIGATOR or complaint.investigator_id != request.user.id:
            raise PermissionDenied("Only the assigned investigator can update the status.")
        new = request.data.get("status")
        if new is None or NEXT_STATUS.get(complaint.status) != new:
            raise ValidationError({"detail": "That status change is not allowed."})
        complaint.status = new
        complaint.save()
        log(complaint, request.user, f"Changed status to {complaint.get_status_display()}")
        return self.detail_response(complaint)

    @action(detail=True, methods=["post"])
    def evidence(self, request, pk=None):
        complaint = self.get_object()
        if request.user.role not in (User.Role.COMPLAINANT, User.Role.INVESTIGATOR):
            raise PermissionDenied("You cannot add evidence.")
        if complaint.status == Status.RESOLVED:
            raise ValidationError({"detail": "This case is already resolved."})
        data = EvidenceUploadSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        file = data.validated_data["file"]
        name = file.name[:255]
        Evidence.objects.create(complaint=complaint, file=file, original_name=name, uploaded_by=request.user)
        log(complaint, request.user, f"Uploaded evidence: {name}"[:255])
        return self.detail_response(complaint, status.HTTP_201_CREATED)


class EvidenceDownloadView(APIView):
    def get(self, request, pk):
        item = get_object_or_404(Evidence, pk=pk, complaint__in=visible_to(request.user))
        try:
            handle = item.file.open("rb")
        except FileNotFoundError:
            raise Http404("File is missing.")
        return FileResponse(handle, as_attachment=True, filename=item.original_name)


class InvestigatorListView(APIView):
    def get(self, request):
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Officers only.")
        people = User.objects.filter(role=User.Role.INVESTIGATOR, is_active=True).order_by("username")
        return Response([{"id": p.id, "name": display_name(p)} for p in people])
