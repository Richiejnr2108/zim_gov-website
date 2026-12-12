from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("faq/", views.faq, name="faq"),
    path("search/", views.search, name="search"),
    path("news/", views.notices, name="notices"),
    path("contact/", views.contact, name="contact"),
    path("cookies/", views.cookie_settings, name="cookies"),
    path("cookies/consent/", views.cookie_consent, name="cookie_consent"),
    path("preferences/theme/", views.set_theme, name="set_theme"),
    path("p/<slug:slug>/", views.page, name="page"),
]
