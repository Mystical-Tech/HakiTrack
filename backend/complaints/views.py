from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from . import ai
from .models import ActivityLog, Complaint, Evidence, Hearing, Notification
from .serializers import (
    AssignSerializer, ComplaintDetailSerializer, ComplaintSerializer, EvidenceUploadSerializer,
    HearingCreateSerializer, NotificationSerializer, display_name,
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
    if user.role == User.Role.TRIBUNAL:  # only cases with a hearing before them
        return complaints.filter(hearings__tribunal_member=user).distinct()
    return complaints.none()


def log(complaint, actor, text):
    ActivityLog.objects.create(complaint=complaint, actor=actor, action=text)


def notify(users, message, complaint):
    for user in users:
        Notification.objects.create(user=user, complaint=complaint, message=message[:255])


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
        notify(User.objects.filter(role=User.Role.OFFICER, is_active=True),
               f"New complaint {complaint.reference}: {complaint.subject}", complaint)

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
        notify([complaint.investigator], f"You were assigned {complaint.reference}", complaint)
        notify([complaint.complainant], f"{complaint.reference} was assigned to an investigator", complaint)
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
        notify([complaint.complainant], f"{complaint.reference} is now: {complaint.get_status_display()}", complaint)
        return self.detail_response(complaint)

    @action(detail=True, methods=["post"])
    def analyse(self, request, pk=None):
        complaint = self.get_object()
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Only a Commission Officer can run the analysis.")
        result = ai.analyse(f"{complaint.subject.rstrip('.')}. {complaint.description}")
        complaint.ai_summary, complaint.ai_category, complaint.ai_source = result["summary"], result["category"], result["source"]
        complaint.save()
        log(complaint, request.user, f"Ran complaint analysis ({'AI service' if result['source'] == 'ai' else 'keyword rules'})")
        return self.detail_response(complaint)

    @action(detail=True, methods=["post"])
    def category(self, request, pk=None):
        complaint = self.get_object()
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Only a Commission Officer can set the category.")
        value = request.data.get("category")
        if value not in ai.CATEGORIES:
            raise ValidationError({"detail": "Unknown category."})
        complaint.ai_category = value
        complaint.save()
        log(complaint, request.user, f"Set category to {value}")
        return self.detail_response(complaint)

    @action(detail=True, methods=["post"])
    def hearing(self, request, pk=None):
        complaint = self.get_object()
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Only a Commission Officer can schedule hearings.")
        if complaint.status == Status.SUBMITTED:
            raise ValidationError({"detail": "Assign an investigator before scheduling a hearing."})
        data = HearingCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        hearing = Hearing.objects.create(complaint=complaint, created_by=request.user, **data.validated_data)
        when = hearing.scheduled_for.astimezone().strftime("%d %b %Y %H:%M")
        log(complaint, request.user, f"Scheduled a hearing for {when} at {hearing.venue} before {display_name(hearing.tribunal_member)}")
        people = {complaint.complainant, hearing.tribunal_member}
        if complaint.investigator:
            people.add(complaint.investigator)
        notify(people, f"Hearing for {complaint.reference} on {when} at {hearing.venue}", complaint)
        return self.detail_response(complaint, status.HTTP_201_CREATED)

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


class TribunalListView(APIView):
    def get(self, request):
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Officers only.")
        people = User.objects.filter(role=User.Role.TRIBUNAL, is_active=True).order_by("username")
        return Response([{"id": p.id, "name": display_name(p)} for p in people])


class NotificationListView(APIView):
    def get(self, request):
        mine = Notification.objects.filter(user=request.user)
        return Response({
            "unread": mine.filter(is_read=False).count(),
            "items": NotificationSerializer(mine[:30], many=True).data,
        })


class NotificationReadView(APIView):
    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReportView(APIView):
    """Numbers for the officer's dashboard. Counts only: no personal details."""

    def get(self, request):
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Officers only.")
        from django.db.models import Count, Q, Sum  # local import keeps the top of the file short
        from payments.models import Payment

        cases = Complaint.objects.all()
        by_status = {s.value: 0 for s in Status}
        by_status.update({row["status"]: row["n"] for row in cases.values("status").annotate(n=Count("id"))})
        by_category = {}
        for row in cases.values("ai_category").annotate(n=Count("id")):
            by_category[row["ai_category"] or "Not analysed"] = row["n"]
        workload = User.objects.filter(role=User.Role.INVESTIGATOR, is_active=True).annotate(
            open=Count("assigned_complaints", filter=~Q(assigned_complaints__status=Status.RESOLVED)),
            resolved=Count("assigned_complaints", filter=Q(assigned_complaints__status=Status.RESOLVED)),
        ).order_by("username")
        paid = Payment.objects.filter(status=Payment.Status.SUCCESS)
        return Response({
            "total": cases.count(),
            "pending": cases.exclude(status=Status.RESOLVED).count(),
            "unassigned": by_status[Status.SUBMITTED],
            "by_status": by_status,
            "by_category": by_category,
            "workload": [{"name": display_name(p), "open": p.open, "resolved": p.resolved} for p in workload],
            "payments": {"count": paid.count(), "total": paid.aggregate(t=Sum("amount"))["t"] or 0},
        })
