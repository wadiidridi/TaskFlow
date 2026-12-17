"""URLs de l'application chatbot (assistant IA)."""

from django.urls import path
from . import views

app_name = "chatbot"

urlpatterns = [
    path("", views.assistant_page, name="assistant"),
    path("c/<int:pk>/", views.assistant_page, name="conversation"),
    path("send/", views.assistant_send, name="send"),
    path("c/<int:pk>/delete/", views.assistant_delete, name="delete"),
]
