from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Case, Count, ExpressionWrapper, FloatField, F, Q, When
from django.db.models import Value
from django.utils import timezone

from .models import Project, ProjectMembership
from .forms import ProjectForm, ProjectMembershipForm


def _can_manage_project(user, project):
    """Vérifie si l'utilisateur peut gérer le projet."""
    if user.is_administrator:
        return True
    if project.project_manager == user:
        return True
    return ProjectMembership.objects.filter(
        project=project, user=user, role=ProjectMembership.Role.MANAGER
    ).exists()


def _can_view_project(user, project):
    """Vérifie si l'utilisateur peut voir le projet."""
    if user.is_administrator:
        return True
    if project.project_manager == user:
        return True
    return ProjectMembership.objects.filter(project=project, user=user).exists()


@login_required
def project_list(request):
    """Liste des projets avec filtres."""
    query = request.GET.get("q", "")
    status_filter = request.GET.get("status", "")
    priority_filter = request.GET.get("priority", "")

    projects = Project.objects.all()
    if not request.user.is_administrator:
        projects = projects.filter(
            Q(memberships__user=request.user) | Q(project_manager=request.user)
        ).distinct()

    if query:
        projects = projects.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if status_filter:
        projects = projects.filter(status=status_filter)
    if priority_filter:
        projects = projects.filter(priority=priority_filter)

    # Agrégats en 1 requête (évite le N+1 : +2 requêtes par projet affiché)
    projects = projects.select_related("project_manager").annotate(
        task_total=Count("tasks", distinct=True),
        task_done=Count("tasks", filter=Q(tasks__status="DONE"), distinct=True),
        member_count=Count("memberships", distinct=True),
    ).annotate(
        # Progression calculée en SQL (0 requête supplémentaire par projet)
        progress_pct=Case(
            When(task_total=0, then=Value(0.0)),
            default=ExpressionWrapper(
                F("task_done") * 100.0 / F("task_total"), output_field=FloatField()
            ),
        )
    ).order_by("-created_date")

    paginator = Paginator(projects, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "projects/list.html", {
        "projects": page_obj,
        "page_obj": page_obj,
        "query": query,
        "status_filter": status_filter,
        "priority_filter": priority_filter,
        "statuses": Project.Status.choices,
        "priorities": Project.Priority.choices,
    })


@login_required
def project_detail(request, pk):
    """Détail d'un projet (stats pré-calculées : 1 requête au lieu de 5+)."""
    project = get_object_or_404(
        Project.objects.select_related("project_manager", "team").annotate(
            task_total=Count("tasks", distinct=True),
            task_done=Count("tasks", filter=Q(tasks__status="DONE"), distinct=True),
            member_count=Count("memberships", distinct=True),
        ),
        pk=pk,
    )
    if not _can_view_project(request.user, project):
        messages.error(request, "Vous n'avez pas accès à ce projet.")
        return redirect("projects:list")
    memberships = ProjectMembership.objects.filter(project=project).select_related("user")
    # Échéances les plus proches d'abord, tâches sans date à la fin
    tasks = project.tasks.select_related("assigned_to").order_by(
        F("due_date").asc(nulls_last=True), "title"
    )
    can_manage = _can_manage_project(request.user, project)
    # Progression calculée depuis les annotations (0 requête supplémentaire)
    progress = (
        round((project.task_done / project.task_total) * 100, 1)
        if project.task_total else 0
    )
    return render(request, "projects/detail.html", {
        "project": project,
        "memberships": memberships,
        "tasks": tasks,
        "task_count": project.task_total,
        "done_count": project.task_done,
        "progress": progress,
        "can_manage": can_manage,
        "can_delete": request.user.is_administrator
        or project.project_manager == request.user,
        "overdue_tasks": [t for t in tasks if t.is_overdue],
    })


@login_required
def project_create(request):
    """Création de projet : le PM est celui choisi dans le formulaire
    (par défaut, le créateur). Le créateur n'est PAS ajouté automatiquement
    comme membre — seuls les membres choisis apparaissent."""
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            manager = form.cleaned_data.get("project_manager") or request.user
            project.project_manager = manager
            project.save()
            ProjectMembership.objects.get_or_create(
                project=project, user=manager,
                defaults={"role": ProjectMembership.Role.MANAGER},
            )
            messages.success(request, f"Le projet '{project.name}' a été créé.")
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectForm()
    return render(request, "projects/form.html", {"form": form, "title": "Créer un projet"})


@login_required
def project_edit(request, pk):
    """Modification de projet.

    Si le chef de projet change, les memberships sont resynchronisés :
    l'ancien PM devient membre simple, le nouveau devient Manager.
    """
    project = get_object_or_404(Project, pk=pk)
    if not _can_manage_project(request.user, project):
        messages.error(request, "Vous n'avez pas la permission de modifier ce projet.")
        return redirect("projects:detail", pk=project.pk)
    if request.method == "POST":
        # Capturé AVANT is_valid() : Django écrit les champs nettoyés
        # directement dans l'instance pendant la validation du ModelForm.
        old_manager = project.project_manager
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            project = form.save()
            new_manager = project.project_manager
            if new_manager != old_manager:
                if old_manager:
                    ProjectMembership.objects.filter(
                        project=project, user=old_manager,
                        role=ProjectMembership.Role.MANAGER,
                    ).update(role=ProjectMembership.Role.MEMBER)
                if new_manager:
                    membership, created = ProjectMembership.objects.get_or_create(
                        project=project, user=new_manager,
                        defaults={"role": ProjectMembership.Role.MANAGER},
                    )
                    if not created and membership.role != ProjectMembership.Role.MANAGER:
                        membership.role = ProjectMembership.Role.MANAGER
                        membership.save()
            messages.success(request, f"Le projet '{project.name}' a été modifié.")
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(request, "projects/form.html", {"form": form, "project": project, "title": "Modifier le projet"})


@login_required
def project_delete(request, pk):
    """Suppression de projet."""
    project = get_object_or_404(Project, pk=pk)
    if not _can_manage_project(request.user, project):
        messages.error(request, "Vous n'avez pas la permission de supprimer ce projet.")
        return redirect("projects:detail", pk=project.pk)
    if request.method == "POST":
        project_name = project.name
        project.delete()
        messages.success(request, f"Le projet '{project_name}' a été supprimé.")
        return redirect("projects:list")
    return render(request, "projects/confirm_delete.html", {"project": project})


@login_required
def project_add_member(request, pk):
    """Ajouter un membre au projet."""
    project = get_object_or_404(Project, pk=pk)
    if not _can_manage_project(request.user, project):
        messages.error(request, "Vous n'avez pas la permission d'ajouter des membres.")
        return redirect("projects:detail", pk=project.pk)
    if request.method == "POST":
        form = ProjectMembershipForm(request.POST)
        if form.is_valid():
            membership = form.save(commit=False)
            membership.project = project
            if ProjectMembership.objects.filter(project=project, user=membership.user).exists():
                messages.error(request, "Cet utilisateur est déjà membre du projet.")
            else:
                membership.save()
                # Un membre ajouté comme Manager devient le chef de projet
                if membership.role == ProjectMembership.Role.MANAGER and \
                        project.project_manager != membership.user:
                    project.project_manager = membership.user
                    project.save(update_fields=["project_manager", "updated_date"])
                messages.success(request, f"{membership.user.get_full_name()} a été ajouté au projet.")
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectMembershipForm()
    return render(request, "projects/add_member.html", {"form": form, "project": project})


@login_required
def project_remove_member(request, pk, user_pk):
    """Retirer un membre du projet."""
    project = get_object_or_404(Project, pk=pk)
    if not _can_manage_project(request.user, project):
        messages.error(request, "Vous n'avez pas la permission de retirer des membres.")
        return redirect("projects:detail", pk=project.pk)
    membership = get_object_or_404(ProjectMembership, project=project, user__pk=user_pk)
    if request.method == "POST":
        membership.delete()
        messages.success(request, f"{membership.user.get_full_name()} a été retiré du projet.")
        return redirect("projects:detail", pk=project.pk)
    return render(request, "projects/confirm_remove_member.html", {"project": project, "member": membership.user})
