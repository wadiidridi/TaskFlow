"""Vues de l'application comments (commentaires de tâches)."""

from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from tasks.models import Task
from notifications.models import Notification
from core.models import ActivityLog

from .models import Comment


@login_required
def comment_list(request):
    """Liste des commentaires (visibles selon le rôle)."""
    comments = Comment.objects.select_related("author", "task").all()
    if not request.user.is_administrator:
        comments = comments.filter(
            task__project__memberships__user=request.user
        ).distinct()
    return render(request, "comments/list.html", {"comments": comments})


@login_required
def add_comment(request, task_pk):
    """Ajouter un commentaire à une tâche (POST uniquement)."""
    if request.method != "POST":
        return redirect("tasks:list")

    task = get_object_or_404(Task, pk=task_pk)
    content = request.POST.get("content", "").strip()

    if not content:
        messages.error(request, "Le commentaire ne peut pas être vide.")
        return redirect("tasks:detail", pk=task.pk)

    if len(content) > 2000:
        messages.error(request, "Le commentaire est trop long (2000 caractères max).")
        return redirect("tasks:detail", pk=task.pk)

    comment = Comment.objects.create(
        task=task, author=request.user, content=content
    )

    # Notifier l'assigné (pas soi-même)
    if task.assigned_to and task.assigned_to != request.user:
        Notification.objects.create(
            user=task.assigned_to,
            title="Nouveau commentaire",
            message=(
                f"{request.user.get_full_name() or request.user.email} a commenté "
                f"« {task.title} »"
            ),
            type=Notification.Type.NEW_COMMENT,
            related_object_id=task.pk,
        )

    ActivityLog.objects.create(
        user=request.user,
        action=ActivityLog.Action.COMMENT_ADDED,
        model_name="Comment",
        object_id=comment.pk,
        object_repr=task.title,
        details="Commentaire ajouté",
    )

    messages.success(request, "Commentaire ajouté.")
    return redirect("tasks:detail", pk=task.pk)
