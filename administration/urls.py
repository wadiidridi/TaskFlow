"""URLs de l'administration customisée TaskFlow."""

from django.urls import path
from . import views

app_name = "administration"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("utilisateurs/", views.users_list, name="users"),
    path("utilisateurs/ajouter/", views.user_create, name="user_create"),
    path("utilisateurs/<int:pk>/modifier/", views.user_edit, name="user_edit"),
    path("utilisateurs/<int:pk>/supprimer/", views.user_delete, name="user_delete"),
]
