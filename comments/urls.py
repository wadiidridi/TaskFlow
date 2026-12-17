"""URLs de l'application comments."""

from django.urls import path
from . import views

app_name = "comments"

urlpatterns = [
    path("", views.comment_list, name="list"),
    path("task/<int:task_pk>/add/", views.add_comment, name="add"),
]
