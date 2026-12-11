from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .serializers import RegisterSerializer, STAFF_ROLES, StaffCreateSerializer, StaffSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class OfficerOnlyMixin:
    def check_permissions(self, request):
        super().check_permissions(request)
        if request.user.role != User.Role.OFFICER:
            raise PermissionDenied("Only a Commission Officer can manage staff.")


class StaffCreateView(OfficerOnlyMixin, generics.ListCreateAPIView):
    def get_queryset(self):
        return User.objects.filter(role__in=STAFF_ROLES).order_by("role", "username")

    def get_serializer_class(self):
        return StaffCreateSerializer if self.request.method == "POST" else StaffSerializer


class StaffDetailView(OfficerOnlyMixin, generics.RetrieveUpdateDestroyAPIView):
    """Officers can edit and remove investigators and tribunal members only."""

    serializer_class = StaffSerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return User.objects.filter(role__in=STAFF_ROLES)

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        try:
            with transaction.atomic():
                user.delete()
            return Response({"removed": True}, status=status.HTTP_200_OK)
        except ProtectedError:
            # They appear in cases or the activity log, so keep the record and block the login.
            user.is_active = False
            user.save()
            return Response({"removed": False, "deactivated": True}, status=status.HTTP_200_OK)


class LoginView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]  # slows down password guessing
    throttle_scope = "login"


class LogoutView(APIView):
    def post(self, request):
        try:
            token = RefreshToken(request.data.get("refresh", ""))
            if str(token["user_id"]) != str(request.user.id):
                raise TokenError("Not your token")
            token.blacklist()
        except TokenError:
            return Response({"detail": "Invalid refresh token."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)
