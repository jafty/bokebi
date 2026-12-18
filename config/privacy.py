import logging
import re

from django.conf import settings

# Only Signal's encrypted username share link (48 bytes in base64url).
SIGNAL_LINK = re.compile(r"https://signal\.me/#eu/[A-Za-z0-9_-]{64}")


def public_options(request):
    link = settings.BOKEBI_SIGNAL_URL
    return {
        "signal_url": link if SIGNAL_LINK.fullmatch(link) and not settings.BOKEBI_PAUSED else "",
        "paused": settings.BOKEBI_PAUSED,
        "controller": settings.BOKEBI_CONTROLLER,
        "hosting_info": settings.BOKEBI_HOSTING_INFO,
        "retention_info": settings.BOKEBI_RETENTION_INFO,
    }


class PublicHeaders:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith("/admin/"):
            response["Content-Security-Policy"] = (
                "default-src 'self'; base-uri 'none'; form-action 'self'; "
                "object-src 'none'; frame-ancestors 'none'"
            )
        if request.path.startswith(("/aide/", "/s/", "/surveys/", "/admin/")):
            response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
            response["Cache-Control"] = "private, no-store, max-age=0"
        if request.path.endswith("/confirmation/") or response.status_code == 410:
            response["Referrer-Policy"] = "no-referrer"
        return response


class SafeRequestFormatter(logging.Formatter):
    def format(self, record):
        # Never pass request paths, exception text or POST data to the handler.
        return f"{record.levelname} {record.name} HTTP {getattr(record, 'status_code', '—')}"
