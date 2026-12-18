from uuid import uuid4

from django.core import signing

FLOW_LIFETIME = 3600


def _salt(request):
    if "help_key" not in request.session:
        request.session["help_key"] = uuid4().hex
    return f"bokebi.help.{request.session['help_key']}"


def start_help(request):
    return signing.dumps(uuid4().hex, salt=_salt(request))


def read_help(request, token):
    try:
        return signing.loads(token, salt=_salt(request), max_age=FLOW_LIFETIME)
    except signing.BadSignature:
        return None


def confirmation(request):
    # The receipt is independent of the contact record, even after decoding.
    return signing.dumps(uuid4().hex, salt=f"receipt.{_salt(request)}")


def valid_confirmation(request, token):
    try:
        signing.loads(token, salt=f"receipt.{_salt(request)}", max_age=FLOW_LIFETIME)
    except signing.BadSignature:
        return False
    return True
