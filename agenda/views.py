"""Vues de l'application agenda (calendrier)."""

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q

from tasks.models import Task
from projects.models import Project

from .models import CalendarEvent
from .forms import CalendarEventForm

# Couleurs des événements selon la priorité d'une tâche
PRIORITY_COLORS = {
    "LOW": "#10b981",
    "MEDIUM": "#6366f1",
    "HIGH": "#f97316",
    "CRITICAL": "#ef4444",
}


def _scope(user):
    """Projets et tâches visibles par l'utilisateur (selon son rôle)."""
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


@login_required
def calendar_view(request):
    """Page du calendrier."""
    if request.method == "POST":
        form = CalendarEventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, f"Événement « {event.title} » ajouté au calendrier.")
            return redirect("agenda:index")
        messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = CalendarEventForm()

    upcoming = (
        CalendarEvent.objects.filter(created_by=request.user).order_by("-start_date")[:5]
    )
    return render(request, "agenda/calendar.html", {"form": form, "upcoming": upcoming})


@login_required
def events_api(request):
    """Événements JSON pour FullCalendar : échéances de tâches,
    deadlines de projets et événements manuels (données réelles)."""
    projects, tasks = _scope(request.user)
    events = []

    # Échéances des tâches (colorées par priorité)
    for task in tasks.filter(due_date__isnull=False).select_related("project"):
        events.append({
            "title": f"📋 {task.title}",
            "start": task.due_date.isoformat(),
            "color": PRIORITY_COLORS.get(task.priority, "#6366f1"),
            "url": f"/tasks/{task.pk}/",
            "type": "task",
        })

    # Échéances des projets
    for project in projects.filter(deadline__isnull=False):
        events.append({
            "title": f"🏁 {project.name}",
            "start": project.deadline.isoformat(),
            "color": "#0ea5e9",
            "url": f"/projects/{project.pk}/",
            "type": "project",
        })

    # Événements manuels
    if request.user.is_administrator:
        manual_events = CalendarEvent.objects.all()
    else:
        manual_events = CalendarEvent.objects.filter(created_by=request.user)
    for event in manual_events:
        item = {
            "title": f"📌 {event.title}",
            "start": event.start_date.isoformat(),
            "color": "#8b5cf6",
            "type": "event",
        }
        if event.end_date:
            item["end"] = event.end_date.isoformat()
        events.append(item)

    return JsonResponse(events, safe=False)
