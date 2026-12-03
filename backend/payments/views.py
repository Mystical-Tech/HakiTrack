import hmac

from django.conf import settings
from django.db import transaction
from django.http import Http404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from complaints.models import Complaint
from complaints.views import log, notify, visible_to
from . import daraja
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "amount", "status", "status_label", "mpesa_receipt", "result_desc", "created_at"]


class PayView(APIView):
    def get(self, request, pk):
        complaint = visible_to(request.user).filter(pk=pk).first()
        if not complaint or complaint.complainant_id != request.user.id:
            raise Http404
        return Response({
            "fee": settings.CERTIFIED_COPY_FEE,
            "payments": PaymentSerializer(complaint.payments.filter(user=request.user), many=True).data,
        })

    def post(self, request, pk):
        if request.user.role != User.Role.COMPLAINANT:
            raise PermissionDenied("Only the complainant pays for certified copies.")
        complaint = visible_to(request.user).filter(pk=pk).first()
        if not complaint:
            raise Http404
        if not request.user.phone:
            raise ValidationError({"detail": "Add an M-Pesa phone number to your account first."})
        if complaint.payments.filter(status=Payment.Status.PENDING).exists():
            raise ValidationError({"detail": "A payment is already waiting for your PIN."})
        # The amount is decided here, never by the browser.
        amount = settings.CERTIFIED_COPY_FEE
        try:
            merchant_id, checkout_id = daraja.stk_push(request.user.phone, amount, complaint.reference)
        except daraja.DarajaError as error:
            raise ValidationError({"detail": str(error)})
        payment = Payment.objects.create(
            complaint=complaint, user=request.user, phone=request.user.phone, amount=amount,
            merchant_request_id=merchant_id, checkout_request_id=checkout_id)
        return Response(PaymentSerializer(payment).data, status=201)


class PaymentStatusView(APIView):
    def get(self, request, pk):
        payment = Payment.objects.filter(pk=pk, user=request.user).first()
        if not payment:
            raise Http404
        return Response(PaymentSerializer(payment).data)


class CallbackView(APIView):
    """Safaricom calls this, not a browser. The secret in the URL is our only check."""
    authentication_classes = []
    permission_classes = []

    def post(self, request, secret):
        if not hmac.compare_digest(secret, settings.MPESA_CALLBACK_SECRET):
            raise Http404
        ok = {"ResultCode": 0, "ResultDesc": "Accepted"}
        try:
            cb = request.data["Body"]["stkCallback"]
            checkout_id, code = cb["CheckoutRequestID"], int(cb["ResultCode"])
        except (KeyError, TypeError, ValueError):
            return Response(ok)
        with transaction.atomic():
            payment = Payment.objects.select_for_update().filter(checkout_request_id=checkout_id).first()
            if not payment or payment.status != Payment.Status.PENDING:
                return Response(ok)  # unknown or repeated callback: ignore
            payment.result_desc = str(cb.get("ResultDesc", ""))[:255]
            items = {i.get("Name"): i.get("Value") for i in (cb.get("CallbackMetadata") or {}).get("Item", [])}
            if code == 0 and int(items.get("Amount", -1)) == payment.amount and items.get("MpesaReceiptNumber"):
                payment.status = Payment.Status.SUCCESS
                payment.mpesa_receipt = str(items["MpesaReceiptNumber"])[:30]
                log(payment.complaint, payment.user, f"Paid KES {payment.amount} for certified copies (M-Pesa {payment.mpesa_receipt})")
                notify([payment.user], f"Payment received for {payment.complaint.reference}: receipt {payment.mpesa_receipt}", payment.complaint)
            else:
                payment.status = Payment.Status.FAILED
            payment.save()
        return Response(ok)
