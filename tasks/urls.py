"""URLs de l'application tasks."""

from django.urls import path
from . import views

app_name = "tasks"

urlpatterns = [
    path("board/", views.kanban_board, name="board"),
    path("", views.task_list, name="list"),
    path("create/", views.task_create, name="create"),
    path("<int:pk>/", views.task_detail, name="detail"),
    path("<int:pk>/edit/", views.task_edit, name="edit"),
    path("<int:pk>/delete/", views.task_delete, name="delete"),
    path("<int:pk>/update-status/", views.task_update_status, name="update_status"),
    path("<int:pk>/assign/", views.task_assign, name="assign"),
    path("<int:pk>/attachment/", views.attachment_upload, name="attachment_upload"),
]
