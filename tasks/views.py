from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.core.paginator import Paginator

from .models import Task, Attachment
from .forms import TaskForm
from projects.models import Project
from core.models import ActivityLog


def _can_access_task(user, task):
    if user.is_administrator:
        return True
    if task.created_by == user or task.assigned_to == user:
        return True
    return task.project.memberships.filter(user=user).exists()


@login_required
def kanban_board(request):
    """Tableau Kanban avec drag & drop."""
    tasks = Task.objects.select_related("project", "assigned_to", "created_by").all()
    return render(request, "tasks/board.html", {
        "tasks": tasks,
        "todo_count": tasks.filter(status="TODO").count(),
        "in_progress_count": tasks.filter(status="IN_PROGRESS").count(),
        "review_count": tasks.filter(status="IN_REVIEW").count(),
        "done_count": tasks.filter(status="DONE").count(),
    })


@login_required
def task_list(request):
    """Liste des tâches avec filtres."""
    query = request.GET.get("q", "")
    status_filter = request.GET.get("status", "")
    priority_filter = request.GET.get("priority", "")
    project_filter = request.GET.get("project", "")

    tasks = Task.objects.select_related("project", "assigned_to").all()
    if not request.user.is_administrator:
        tasks = tasks.filter(
            Q(assigned_to=request.user) | Q(created_by=request.user) |
            Q(project__memberships__user=request.user)
        ).distinct()

    if query:
        tasks = tasks.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    if project_filter:
        tasks = tasks.filter(project_id=project_filter)

    paginator = Paginator(tasks, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    projects = Project.objects.all()
    return render(request, "tasks/list.html", {
        "tasks": page_obj,
        "page_obj": page_obj,
        "projects": projects,
        "query": query,
        "status_filter": status_filter,
        "priority_filter": priority_filter,
        "project_filter": project_filter,
    })


@login_required
def task_detail(request, pk):
    """Détail d'une tâche (relations préchargées, 1 requête au lieu de N)."""
    task = get_object_or_404(
        Task.objects.select_related(
            "project", "project__project_manager", "assigned_to", "created_by"
        ),
        pk=pk,
    )
    if not _can_access_task(request.user, task):
        messages.error(request, "Accès refusé à cette tâche.")
        return redirect("tasks:list")
    comments = list(task.comments.select_related("author").all())
    attachments = list(task.attachments.select_related("uploaded_by").all())

    # Candidats à l'assignation : membres du projet + chef de projet
    # + créateur + assigné actuel (dédupliqués), en 1 seule requête.
    from django.contrib.auth import get_user_model

    User = get_user_model()
    assignable = (
        User.objects.filter(
            Q(project_memberships__project=task.project)
            | Q(managed_projects=task.project)
            | Q(pk=task.created_by_id)
            | Q(pk=task.assigned_to_id)
        )
        .distinct()
        .order_by("last_name", "first_name", "email")
    )

    return render(request, "tasks/detail.html", {
        "task": task,
        "comments": comments,
        "comment_count": len(comments),
        "attachments": attachments,
        "attachment_count": len(attachments),
        "assignable_users": assignable,
        "can_delete": request.user.is_administrator
        or task.created_by == request.user,
        "can_edit": request.user.is_administrator
        or task.created_by == request.user
        or task.assigned_to == request.user
        or task.project.project_manager == request.user,
    })


@login_required
def task_create(request):
    """Création de tâche."""
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            ActivityLog.objects.create(
                user=request.user,
                action=ActivityLog.Action.TASK_CREATED,
                model_name="Task",
                object_id=task.pk,
                object_repr=task.title,
                details=f"Tâche créée dans le projet {task.project.name}",
            )
            messages.success(request, f"Tâche '{task.title}' créée avec succès.")
            return redirect("tasks:detail", pk=task.pk)
    else:
        form = TaskForm()
    return render(request, "tasks/form.html", {"form": form, "title": "Nouvelle tâche"})


@login_required
def task_edit(request, pk):
    """Modification de tâche."""
    task = get_object_or_404(Task, pk=pk)
    if not _can_access_task(request.user, task):
        messages.error(request, "Vous ne pouvez pas modifier cette tâche.")
        return redirect("tasks:detail", pk=task.pk)
    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            old_status = task.status
            task = form.save()
            if old_status != task.status:
                ActivityLog.objects.create(
                    user=request.user,
                    action=ActivityLog.Action.TASK_STATUS_CHANGED,
                    model_name="Task",
                    object_id=task.pk,
                    object_repr=task.title,
                    details=f"Statut changé de {old_status} à {task.status}",
                )
            messages.success(request, f"Tâche '{task.title}' modifiée.")
            return redirect("tasks:detail", pk=task.pk)
    else:
        form = TaskForm(instance=task)
    return render(request, "tasks/form.html", {"form": form, "task": task, "title": "Modifier la tâche"})


@login_required
def task_delete(request, pk):
    """Suppression de tâche."""
    task = get_object_or_404(Task, pk=pk)
    if not request.user.is_administrator and task.created_by != request.user:
        messages.error(request, "Vous ne pouvez pas supprimer cette tâche.")
        return redirect("tasks:detail", pk=task.pk)
    if request.method == "POST":
        task_name = task.title
        task.delete()
        messages.success(request, f"Tâche '{task_name}' supprimée.")
        return redirect("tasks:list")
    return render(request, "tasks/confirm_delete.html", {"task": task})


@require_POST
@login_required
def task_update_status(request, pk):
    """Endpoint AJAX pour changer le statut (drag & drop Kanban)."""
    task = get_object_or_404(Task, pk=pk)
    if not _can_access_task(request.user, task):
        return JsonResponse({"success": False, "error": "Accès refusé"}, status=403)

    new_status = request.POST.get("status")
    if new_status not in dict(Task.Status.choices):
        return JsonResponse({"success": False, "error": "Statut invalide"}, status=400)

    old_status = task.status
    task.status = new_status
    task.save()

    ActivityLog.objects.create(
        user=request.user,
        action=ActivityLog.Action.TASK_STATUS_CHANGED,
        model_name="Task",
        object_id=task.pk,
        object_repr=task.title,
        details=f"Kanban: {old_status} → {new_status}",
    )

    return JsonResponse({
        "success": True,
        "task_id": task.pk,
        "new_status": new_status,
        "new_status_display": task.get_status_display(),
    })


@login_required
@require_POST
def task_assign(request, pk):
    """Assigner une tâche (formulaire ou AJAX)."""
    task = get_object_or_404(Task, pk=pk)
    if not _can_access_task(request.user, task):
        messages.error(request, "Accès refusé à cette tâche.")
        return redirect("tasks:detail", pk=task.pk)

    user_id = request.POST.get("user_id")
    from django.contrib.auth import get_user_model
    User = get_user_model()
    try:
        assignee = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(
                {"success": False, "error": "Utilisateur introuvable"}, status=404
            )
        messages.error(request, "Utilisateur introuvable.")
        return redirect("tasks:detail", pk=task.pk)

    task.assigned_to = assignee
    task.save()

    if assignee != request.user:
        from notifications.models import Notification

        Notification.objects.create(
            user=assignee,
            title="Nouvelle tâche assignée",
            message=(
                f"{request.user.get_full_name() or request.user.email} vous a assigné "
                f"la tâche « {task.title} »"
            ),
            type=Notification.Type.TASK_ASSIGNED,
            related_object_id=task.pk,
        )

    ActivityLog.objects.create(
        user=request.user,
        action=ActivityLog.Action.TASK_ASSIGNED,
        model_name="Task",
        object_id=task.pk,
        object_repr=task.title,
        details=f"Assignée à {assignee.get_full_name()}",
    )

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"success": True, "assigned_to": assignee.get_full_name()})

    messages.success(request, f"Tâche assignée à {assignee.get_full_name()}.")
    return redirect("tasks:detail", pk=task.pk)


@login_required
@require_POST
def attachment_upload(request, pk):
    """Téléverser une pièce jointe sur une tâche."""
    task = get_object_or_404(Task, pk=pk)
    if not _can_access_task(request.user, task):
        messages.error(request, "Accès refusé à cette tâche.")
        return redirect("tasks:detail", pk=task.pk)

    uploaded = request.FILES.get("file")
    if not uploaded:
        messages.error(request, "Aucun fichier sélectionné.")
        return redirect("tasks:detail", pk=task.pk)

    if uploaded.size > Attachment.MAX_FILE_SIZE:
        messages.error(request, "Fichier trop volumineux (10 Mo maximum).")
        return redirect("tasks:detail", pk=task.pk)

    attachment = Attachment(
        task=task, file=uploaded, filename=uploaded.name, uploaded_by=request.user
    )
    attachment.content_type = uploaded.content_type or ""
    attachment.save()

    ActivityLog.objects.create(
        user=request.user,
        action=ActivityLog.Action.ATTACHMENT_ADDED,
        model_name="Attachment",
        object_id=attachment.pk,
        object_repr=attachment.filename,
        details=f"Pièce jointe ajoutée à {task.title}",
    )

    messages.success(request, f"« {attachment.filename} » ajouté à la tâche.")
    return redirect("tasks:detail", pk=task.pk)
