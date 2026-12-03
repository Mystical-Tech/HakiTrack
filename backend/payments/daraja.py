"""All talk with Safaricom's Daraja API lives here, so tests can replace it."""
import base64
from datetime import datetime

import requests
from django.conf import settings

TIMEOUT = 20


class DarajaError(Exception):
    pass


def _token():
    try:
        r = requests.get(
            f"{settings.MPESA_BASE_URL}/oauth/v1/generate?grant_type=client_credentials",
            auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET), timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()["access_token"]
    except (requests.RequestException, KeyError, ValueError):
        raise DarajaError("Could not get an M-Pesa access token. Check your keys.")


def stk_push(phone, amount, reference):
    """Ask Safaricom to pop a PIN prompt on the customer's phone."""
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{stamp}".encode()).decode()
    body = {
        "BusinessShortCode": settings.MPESA_SHORTCODE, "Password": password, "Timestamp": stamp,
        "TransactionType": "CustomerPayBillOnline", "Amount": int(amount), "PartyA": phone,
        "PartyB": settings.MPESA_SHORTCODE, "PhoneNumber": phone,
        "CallBackURL": f"{settings.MPESA_CALLBACK_BASE}/api/mpesa/callback/{settings.MPESA_CALLBACK_SECRET}/",
        "AccountReference": reference[:12], "TransactionDesc": "Certified copy",
    }
    try:
        r = requests.post(f"{settings.MPESA_BASE_URL}/mpesa/stkpush/v1/processrequest", json=body,
                          headers={"Authorization": f"Bearer {_token()}"}, timeout=TIMEOUT)
        data = r.json()
    except (requests.RequestException, ValueError):
        raise DarajaError("M-Pesa did not respond. Try again.")
    if data.get("ResponseCode") != "0":
        raise DarajaError(data.get("errorMessage") or data.get("ResponseDescription") or "M-Pesa refused the request.")
    return data["MerchantRequestID"], data["CheckoutRequestID"]
