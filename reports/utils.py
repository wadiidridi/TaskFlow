"""Partage de périmètre (projets/tâches) pour les rapports."""

from django.db.models import Q

from projects.models import Project
from tasks.models import Task


def get_scope(user):
    """Retourne (projets, tâches) visibles par l'utilisateur selon son rôle."""
    if user.is_administrator:
        return Project.objects.all(), Task.objects.all()
    projects = Project.objects.filter(
        Q(memberships__user=user) | Q(project_manager=user)
    ).distinct()
    tasks = Task.objects.filter(
        Q(assigned_to=user)
        | Q(created_by=user)
        | Q(project__memberships__user=user)
    ).distinct()
    return projects, tasks
