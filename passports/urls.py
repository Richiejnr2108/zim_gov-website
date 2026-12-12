from django.urls import path

from . import views

app_name = "passports"

urlpatterns = [
    path("requirements/", views.requirements, name="requirements"),
    path("apply/", views.apply, name="apply"),
    path("apply/success/<str:reference>/", views.success, name="success"),
    path("track/", views.track, name="track"),
    path("applications/<str:reference>/", views.application_detail, name="detail"),
    path("applications/<str:reference>/documents/<str:field>/", views.document, name="document"),
    path("officer/", views.officer_queue, name="officer_queue"),
    path("officer/<str:reference>/", views.officer_detail, name="officer_detail"),
]
