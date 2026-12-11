import base64
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone


SANDBOX = "https://sandbox.safaricom.co.ke"
TOKEN_KEY = "daraja-access-token"
QUERY_BACKOFF_KEY = "daraja-query-backoff"


class DarajaError(Exception):
    pass


class DarajaRejected(DarajaError):
    pass


class DarajaRateLimited(DarajaError):
    def __init__(self, retry_after=60):
        super().__init__("The Daraja sandbox is busy. Wait a moment and try again.")
        self.retry_after = retry_after


def public_url(route, token):
    base = settings.MPESA_CALLBACK_BASE_URL.strip().rstrip("/")
    if not base.startswith("https://"):
        raise DarajaRejected("Set MPESA_CALLBACK_BASE_URL to your public https address (your ngrok URL).")
    return base + reverse(route, kwargs={"pk": token})


def _send(path, authorization, payload=None):
    headers = {"Authorization": authorization, "Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    request = Request(SANDBOX + path, data=data, headers=headers)
    try:
        with urlopen(request, timeout=15) as response:
            body = json.load(response)
    except HTTPError as error:
        if error.code == 429:
            raise DarajaRateLimited() from error
        try:
            detail = json.load(error).get("errorMessage", "")
        except (ValueError, AttributeError):
            detail = ""
        if error.code in (400, 401, 403, 404, 422):
            raise DarajaRejected("M-Pesa rejected the request. " + detail) from error
        raise DarajaError("M-Pesa is temporarily unavailable.") from error
    except (URLError, OSError, ValueError) as error:
        raise DarajaError("M-Pesa is temporarily unavailable.") from error
    if not isinstance(body, dict):
        raise DarajaError("M-Pesa returned an unexpected response.")
    return body


def _access_token():
    token = cache.get(TOKEN_KEY)
    if token:
        return token
    credentials = f"{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}".encode()
    authorization = "Basic " + base64.b64encode(credentials).decode()
    body = _send("/oauth/v1/generate?grant_type=client_credentials", authorization)
    token = body.get("access_token")
    if not token:
        raise DarajaRejected("Could not log in to M-Pesa. Check the consumer key and secret.")
    cache.set(TOKEN_KEY, token, 3000)
    return token


def _post(path, payload):
    return _send(path, "Bearer " + _access_token(), payload)


def _stk(path, fields):
    shortcode = settings.MPESA_SHORTCODE
    timestamp = timezone.localtime().strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(f"{shortcode}{settings.MPESA_PASSKEY}{timestamp}".encode()).decode()
    return _post(path, {"BusinessShortCode": shortcode, "Password": password, "Timestamp": timestamp, **fields})


def start_checkout(payment, callback):
    if payment.job_id:
        description = "KaziFlex job fee"
    elif payment.subscription_id:
        description = "KaziFlex plan"
    else:
        description = "KaziFlex wages"
    body = _stk("/mpesa/stkpush/v1/processrequest", {
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(payment.amount),
        "PartyA": payment.phone,
        "PartyB": settings.MPESA_SHORTCODE,
        "PhoneNumber": payment.phone,
        "CallBackURL": callback,
        "AccountReference": payment.pk.hex[:12],
        "TransactionDesc": description,
    })
    if str(body.get("ResponseCode")) != "0":
        raise DarajaRejected("M-Pesa declined the payment request. " + str(body.get("errorMessage") or body.get("ResponseDescription") or ""))
    checkout_id = body.get("CheckoutRequestID")
    merchant_id = body.get("MerchantRequestID")
    if not checkout_id or not merchant_id:
        raise DarajaError("M-Pesa has not confirmed receipt of the payment request.")
    return checkout_id, merchant_id


def query_checkout(checkout_id):
    if cache.get(QUERY_BACKOFF_KEY):
        raise DarajaRateLimited()
    try:
        return _stk("/mpesa/stkpushquery/v1/query", {"CheckoutRequestID": checkout_id})
    except DarajaRateLimited as error:
        cache.set(QUERY_BACKOFF_KEY, True, error.retry_after)
        raise


def security_credential():
    if settings.MPESA_SECURITY_CREDENTIAL:
        return settings.MPESA_SECURITY_CREDENTIAL
    path = Path(settings.MPESA_CERTIFICATE_PATH)
    if not path.exists():
        raise DarajaRejected("Wage payouts need the Daraja sandbox certificate. Save it as billing/SandboxCertificate.cer.")
    from cryptography import x509
    from cryptography.hazmat.primitives.asymmetric import padding

    data = path.read_bytes()
    try:
        certificate = x509.load_pem_x509_certificate(data)
    except ValueError:
        certificate = x509.load_der_x509_certificate(data)
    encrypted = certificate.public_key().encrypt(settings.MPESA_INITIATOR_PASSWORD.encode(), padding.PKCS1v15())
    return base64.b64encode(encrypted).decode()


def send_wages(payment, worker_phone, result_url):
    body = _post("/mpesa/b2c/v1/paymentrequest", {
        "InitiatorName": settings.MPESA_INITIATOR_USERNAME,
        "SecurityCredential": security_credential(),
        "CommandID": "BusinessPayment",
        "Amount": int(payment.amount),
        "PartyA": settings.MPESA_B2C_SHORTCODE,
        "PartyB": worker_phone,
        "Remarks": "KaziFlex wages",
        "QueueTimeOutURL": result_url,
        "ResultURL": result_url,
    })
    if str(body.get("ResponseCode")) != "0":
        raise DarajaRejected("M-Pesa declined the wage payout. " + str(body.get("errorMessage") or body.get("ResponseDescription") or ""))
    return body.get("ConversationID", "")
