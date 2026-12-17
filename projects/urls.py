"""URLs de l'application projects."""

from django.urls import path
from . import views

app_name = "projects"

urlpatterns = [
    path("", views.project_list, name="list"),
    path("create/", views.project_create, name="create"),
    path("<int:pk>/", views.project_detail, name="detail"),
    path("<int:pk>/edit/", views.project_edit, name="edit"),
    path("<int:pk>/delete/", views.project_delete, name="delete"),
    path("<int:pk>/add-member/", views.project_add_member, name="add_member"),
    path("<int:pk>/remove-member/<int:user_pk>/", views.project_remove_member, name="remove_member"),
]
