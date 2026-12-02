from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("complaints", views.ComplaintViewSet, basename="complaint")

urlpatterns = [
    path("investigators/", views.InvestigatorListView.as_view()),
    path("evidence/<int:pk>/download/", views.EvidenceDownloadView.as_view()),
] + router.urls
