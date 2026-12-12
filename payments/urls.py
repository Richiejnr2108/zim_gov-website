from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("start/<str:reference>/", views.start, name="start"),
    path("return/<str:reference>/", views.payment_return, name="return"),
    path("notify/<str:provider>/", views.notify, name="notify"),
    path("simulator/<str:reference>/", views.mock_checkout, name="mock_checkout"),
]
