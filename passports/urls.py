from django.urls import path

from . import views

app_name = "passports"

urlpatterns = [
    path("", views.home, name="home"),
    path("requirements/", views.requirements, name="requirements"),
    path("apply/", views.apply, name="apply"),
    path("apply/success/<str:reference>/", views.success, name="success"),
    path("track/", views.track, name="track"),
]
