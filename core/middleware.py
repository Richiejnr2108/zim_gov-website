from urllib.parse import urlsplit

from django.conf import settings


def _gateway_origin():
    """Origin of the payment provider's hosted checkout, if configured."""
    url = settings.CBZ.get("BASE_URL") if settings.PAYMENT_GATEWAY == "cbz" else ""
    parts = urlsplit(url or "")
    return f"{parts.scheme}://{parts.netloc}" if parts.scheme and parts.netloc else ""


class SecurityHeadersMiddleware:
    """Adds a Content-Security-Policy and Permissions-Policy to every response.

    The public site only loads its own scripts, styles and images, so the
    policy is strict (no inline scripts or styles). The Django admin uses
    inline scripts, so it gets a looser policy.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        # Browsers apply form-action to redirects after a form POST, so the
        # "Pay now" form must be allowed to end up on the gateway's site.
        gateway = _gateway_origin()
        form_action = f"'self' {gateway}".strip()
        self.strict = (
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; "
            f"font-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action {form_action}; "
            "base-uri 'self'; object-src 'none'"
        )
        self.admin = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
        )

    def __call__(self, request):
        response = self.get_response(request)
        if "Content-Security-Policy" not in response:
            response["Content-Security-Policy"] = self.admin if request.path.startswith("/admin/") else self.strict
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(self)")
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        return response
