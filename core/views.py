"""Vues de l'application core (pages transverses)."""

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone

from accounts.forms import CustomUserCreationForm
from projects.models import Project
from tasks.models import Task
from core.models import ActivityLog


def landing(request):
    """Landing page publique - page d'accueil avant connexion."""
    if request.user.is_authenticated:
        return redirect("core:home")
    return render(request, "core/landing.html")


def home(request):
    """Tableau de bord principal avec statistiques réelles.

    Les visiteurs non connectés voient la page d'accueil publique (landing).
    """
    if not request.user.is_authenticated:
        return landing(request)

    user = request.user
    today = timezone.now().date()
    # Filtre selon le rôle
    if user.is_administrator:
        projects = Project.objects.all()
        tasks = Task.objects.all()
    else:
        projects = Project.objects.filter(
            Q(memberships__user=user) | Q(project_manager=user)
        ).distinct()
        tasks = Task.objects.filter(
            Q(assigned_to=user) | Q(created_by=user) |
            Q(project__memberships__user=user)
        ).distinct()

    # Statistiques projets
    total_projects = projects.count()
    active_projects = projects.filter(status=Project.Status.ACTIVE).count()
    completed_projects = projects.filter(status=Project.Status.COMPLETED).count()

    # Statistiques tâches
    total_tasks = tasks.count()
    done_tasks = tasks.filter(status=Task.Status.DONE).count()
    in_progress_tasks = tasks.filter(status=Task.Status.IN_PROGRESS).count()
    todo_tasks = tasks.filter(status=Task.Status.TODO).count()
    review_tasks = tasks.filter(status=Task.Status.IN_REVIEW).count()
    overdue_tasks = tasks.filter(
        due_date__lt=today
    ).exclude(status=Task.Status.DONE).count()

    # Tâches assignées à l'utilisateur
    my_tasks = tasks.filter(assigned_to=user).exclude(status=Task.Status.DONE).order_by('due_date')[:5]

    # Activité récente
    recent_activities = ActivityLog.objects.filter(
        Q(user=user) | Q(model_name="Project", object_id__in=projects.values_list("pk", flat=True))
    ).select_related("user")[:6]

    # Projets récents
    recent_projects = projects.order_by("-created_date")[:4]

    context = {
        "user": user,
        "total_projects": total_projects,
        "active_projects": active_projects,
        "completed_projects": completed_projects,
        "total_tasks": total_tasks,
        "done_tasks": done_tasks,
        "in_progress_tasks": in_progress_tasks,
        "todo_tasks": todo_tasks,
        "review_tasks": review_tasks,
        "overdue_tasks": overdue_tasks,
        "my_tasks": my_tasks,
        "recent_activities": recent_activities,
        "recent_projects": recent_projects,
        # Pour le graphique
        "chart_todo": todo_tasks,
        "chart_in_progress": in_progress_tasks,
        "chart_in_review": review_tasks,
        "chart_done": done_tasks,
    }
    return render(request, "core/home.html", context)


def register(request):
    """Inscription d'un nouvel utilisateur."""
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Bienvenue sur TaskFlow ! Votre compte a été créé avec succès.")
            return redirect("core:home")
    else:
        form = CustomUserCreationForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def search(request):
    """Recherche globale : projets, tâches et utilisateurs (selon permissions)."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    q = request.GET.get("q", "").strip()
    context = {"q": q, "projects": [], "tasks": [], "users": [], "total_results": 0}

    if q:
        user = request.user

        # Projets visibles selon le rôle
        if user.is_administrator:
            projects = Project.objects.all()
            tasks = Task.objects.all()
            users = User.objects.all()
        else:
            projects = Project.objects.filter(
                Q(memberships__user=user) | Q(project_manager=user)
            ).distinct()
            tasks = Task.objects.filter(
                Q(project__memberships__user=user)
                | Q(assigned_to=user) | Q(created_by=user)
            ).distinct()
            # Utilisateurs partageant au moins une équipe avec soi, ou soi-même
            users = User.objects.filter(
                Q(pk=user.pk) | Q(teams__memberships__user=user)
            ).distinct()

        projects = projects.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        ).select_related("project_manager")[:10]
        tasks = tasks.filter(
            Q(title__icontains=q) | Q(description__icontains=q)
        ).select_related("project", "assigned_to")[:15]
        users = users.filter(
            Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )[:10]

        context.update({
            "projects": projects,
            "tasks": tasks,
            "users": users,
            "total_results": len(projects) + len(tasks) + len(users),
        })

    return render(request, "core/search.html", context)