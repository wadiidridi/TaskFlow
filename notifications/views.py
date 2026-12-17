"""Vues de l'application notifications."""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    """Liste des notifications de l'utilisateur."""
    notifications = Notification.objects.filter(user=request.user)
    unread = notifications.filter(is_read=False).count()
    return render(
        request,
        "notifications/list.html",
        {"notifications": notifications, "unread_count": unread},
    )


@login_required
@require_POST
def mark_read(request, pk):
    """Marquer une notification comme lue."""
    notification = get_object_or_404(
        Notification, pk=pk, user=request.user
    )
    notification.mark_as_read()
    return redirect("notifications:list")


@login_required
@require_POST
def mark_all_read(request):
    """Marquer toutes les notifications comme lues."""
    updated = Notification.objects.filter(user=request.user, is_read=False).update(
        is_read=True
    )
    messages.success(
        request, f"{updated} notification{'s' if updated > 1 else ''} marquée"
        f"{'s' if updated > 1 else ''} comme lue{'s' if updated > 1 else ''}."
    )
    return redirect("notifications:list")
