"""URLs de l'application teams."""

from django.urls import path
from . import views

app_name = "teams"

urlpatterns = [
    path("", views.team_list, name="list"),
    path("create/", views.team_create, name="create"),
    path("<int:pk>/", views.team_detail, name="detail"),
    path("<int:pk>/edit/", views.team_edit, name="edit"),
    path("<int:pk>/delete/", views.team_delete, name="delete"),
    path("<int:pk>/add-member/", views.team_add_member, name="add_member"),
    path("<int:pk>/remove-member/<int:user_pk>/", views.team_remove_member, name="remove_member"),
]
