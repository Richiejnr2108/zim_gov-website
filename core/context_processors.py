from .cookies import THEME_COOKIE, has_consent, read_consent
from .models import Page


def site_chrome(request):
    consent = read_consent(request)
    theme = request.COOKIES.get(THEME_COOKIE) if has_consent(request, "preferences") else None
    user = getattr(request, "user", None)
    return {
        "cookie_consent_given": consent is not None,
        "cookie_preferences_allowed": bool(consent and "preferences" in consent),
        "theme": theme if theme in ("light", "dark") else "",
        "footer_pages": Page.objects.live().filter(show_in_footer=True).only("slug", "title"),
        "is_officer": bool(
            user and user.is_authenticated and user.has_perm("passports.change_renewalapplication")
        ),
    }
