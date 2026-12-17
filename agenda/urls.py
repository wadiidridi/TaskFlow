"""URLs de l'application agenda."""

from django.urls import path
from . import views

app_name = "agenda"

urlpatterns = [
    path("", views.calendar_view, name="index"),
    path("events/", views.events_api, name="events"),
]
