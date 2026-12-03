from django.urls import path

from . import views

urlpatterns = [
    path("complaints/<int:pk>/pay/", views.PayView.as_view()),
    path("payments/<int:pk>/", views.PaymentStatusView.as_view()),
    path("mpesa/callback/<str:secret>/", views.CallbackView.as_view()),
]
