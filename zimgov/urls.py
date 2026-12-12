from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from core import pwa

admin.site.site_header = "Zim.gov Passport Office — Staff Admin"
admin.site.site_title = "Zim.gov Admin"
admin.site.index_title = "Passport services administration"

urlpatterns = [
    path("manifest.webmanifest", pwa.manifest, name="manifest"),
    path("sw.js", pwa.service_worker, name="service_worker"),
    path("offline/", pwa.offline, name="offline"),
    path("admin/", admin.site.urls),
    path("account/", include("accounts.urls")),
    path("payments/", include("payments.urls")),
    path("chatbot/", include("chatbot.urls")),
    path("", include("passports.urls")),
    path("", include("core.urls")),
]

handler403 = "core.views.error_403"
handler404 = "core.views.error_404"
handler500 = "core.views.error_500"

if settings.DEBUG or settings.SERVE_PUBLIC_MEDIA:
    # Development only: serve PUBLIC uploads (carousel pictures etc.).
    # Applicant documents are never served this way - see passports.views.document.
    # In production let the web server serve MEDIA_ROOT/public/ only.
    prefix = settings.MEDIA_URL.lstrip("/") + settings.PUBLIC_MEDIA_PREFIX
    urlpatterns += [
        re_path(rf"^{prefix}(?P<path>.*)$", serve,
                {"document_root": settings.MEDIA_ROOT / settings.PUBLIC_MEDIA_PREFIX}),
    ]
