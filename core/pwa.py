"""
Progressive Web App support: lets people install Zim.gov on Android and iPhone
home screens, opens full-screen like an app, and loads fast by caching the
site's CSS, JavaScript and images on the phone.

The manifest and service worker are served from the site root ("/") because a
service worker can only control pages at or below the path it is served from.
"""
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.views.decorators.cache import cache_control

# Bump this when you want every installed copy to drop its old cache.
CACHE_VERSION = "zimgov-v2"

PRECACHE_STATIC = [
    "css/site.css",
    "js/site.js",
    "js/chatbot.js",
    "js/pwa.js",
    "img/emblem.svg",
    "img/zim-flag.svg",
    "img/favicon.svg",
    "pwa/icon-192.png",
]


@cache_control(max_age=60 * 60 * 24)
def manifest(request):
    data = {
        "name": f"{settings.SITE_NAME} Passport Services",
        "short_name": settings.SITE_NAME,
        "description": "Renew an expired Zimbabwean passport: apply, pay and track your application. "
                       "Independent project, not affiliated with the Government of Zimbabwe.",
        "id": "/",
        "start_url": "/?source=app",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": "#3b2616",
        "theme_color": "#3b2616",
        "lang": "en",
        "categories": ["government", "utilities"],
        "icons": [
            {"src": static("pwa/icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": static("pwa/icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": static("pwa/icon-maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [
            {"name": "Start renewal", "url": "/apply/", "icons": [{"src": static("pwa/icon-192.png"), "sizes": "192x192"}]},
            {"name": "Track application", "url": "/track/", "icons": [{"src": static("pwa/icon-192.png"), "sizes": "192x192"}]},
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


@cache_control(no_cache=True)  # browsers must always check for a new service worker
def service_worker(request):
    js = render_to_string("pwa/sw.js", {
        "cache_version": CACHE_VERSION,
        "offline_url": "/offline/",
        "precache": [static(p) for p in PRECACHE_STATIC],
        "static_prefix": settings.STATIC_URL if settings.STATIC_URL.startswith("/") else "/" + settings.STATIC_URL,
    })
    return HttpResponse(js, content_type="application/javascript")


def offline(request):
    return render(request, "core/offline.html")
