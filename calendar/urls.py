"""URLs de l'application calendar."""

from django.urls import path
from . import views

app_name = "calendar"

urlpatterns = [
    path("", views.calendar_view, name="index"),
]
