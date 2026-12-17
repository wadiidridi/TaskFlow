"""Vues de l'administration customisée TaskFlow.

Back-office français dans le style TaskFlow (cartes, badges, boutons
dégradés) : statistiques, liste + recherche des utilisateurs, création,
modification et suppression. Réservé aux comptes de rôle Administrator.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from core.models import ActivityLog
from projects.models import Project
from tasks.models import Task
from teams.models import Team

from .forms import AdminUserForm


def _admin_required(request):
    """Vrai si l'utilisateur est administrateur, sinon message + redirection."""
    if request.user.is_administrator:
        return True
    messages.error(request, "Accès réservé aux administrateurs.")
    return False


@login_required
def dashboard(request):
    """Tableau de bord de l'administration : compteurs et dernières activités."""
    if not _admin_required(request):
        return redirect("core:home")

    today = timezone.now().date()
    users = User.objects.all().order_by("-date_joined")
    tasks = Task.objects.all()

    context = {
        "total_users": users.count(),
        "admin_count": users.filter(role=User.Role.ADMINISTRATOR).count(),
        "pm_count": users.filter(role=User.Role.PROJECT_MANAGER).count(),
        "member_count": users.filter(role=User.Role.TEAM_MEMBER).count(),
        "total_teams": Team.objects.count(),
        "total_projects": Project.objects.count(),
        "total_tasks": tasks.count(),
        "done_tasks": tasks.filter(status=Task.Status.DONE).count(),
        "overdue_tasks": tasks.filter(due_date__lt=today)
        .exclude(status=Task.Status.DONE)
        .count(),
        "recent_users": users[:5],
        "recent_activities": ActivityLog.objects.select_related("user")[:8],
    }
    return render(request, "administration/dashboard.html", context)


@login_required
def users_list(request):
    """Liste des utilisateurs avec recherche et filtre par rôle."""
    if not _admin_required(request):
        return redirect("core:home")

    query = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "")

    users = User.objects.all().order_by("last_name", "first_name", "email")
    if query:
        users = users.filter(
            Q(email__icontains=query)
            | Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    if role_filter:
        users = users.filter(role=role_filter)

    paginator = Paginator(users, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "administration/users_list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "role_filter": role_filter,
            "roles": User.Role.choices,
            "total_users": User.objects.count(),
        },
    )


@login_required
def user_create(request):
    """Création d'un utilisateur depuis le back-office."""
    if not _admin_required(request):
        return redirect("core:home")

    if request.method == "POST":
        form = AdminUserForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"L'utilisateur '{user.email}' a été créé.")
            return redirect("administration:users")
    else:
        form = AdminUserForm()

    return render(
        request,
        "administration/user_form.html",
        {"form": form, "title": "Nouvel utilisateur", "creating": True},
    )


@login_required
def user_edit(request, pk):
    """Modification d'un utilisateur (rôle, infos, mot de passe éventuel)."""
    if not _admin_required(request):
        return redirect("core:home")

    target = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = AdminUserForm(request.POST, instance=target)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"L'utilisateur '{user.email}' a été mis à jour.")
            return redirect("administration:users")
    else:
        form = AdminUserForm(instance=target)

    return render(
        request,
        "administration/user_form.html",
        {"form": form, "title": "Modifier l'utilisateur", "target": target},
    )


@login_required
def user_delete(request, pk):
    """Suppression d'un utilisateur (page de confirmation, jamais son propre compte)."""
    if not _admin_required(request):
        return redirect("core:home")

    target = get_object_or_404(User, pk=pk)
    if target.pk == request.user.pk:
        messages.error(request, "Vous ne pouvez pas supprimer votre propre compte.")
        return redirect("administration:users")

    if request.method == "POST":
        email = target.email
        target.delete()
        messages.success(request, f"L'utilisateur '{email}' a été supprimé.")
        return redirect("administration:users")

    return render(
        request,
        "administration/user_confirm_delete.html",
        {"target": target},
    )
