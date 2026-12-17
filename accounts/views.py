"""Vues de l'application accounts (authentification et profil)."""

from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator

from .forms import CustomUserCreationForm, CustomUserChangeForm
from core.models import ActivityLog


def register(request):
    """Inscription d'un nouvel utilisateur."""
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            ActivityLog.objects.create(
                user=user,
                action=ActivityLog.Action.PROJECT_CREATED,
                model_name="User",
                object_id=user.pk,
                object_repr=user.email,
                details="Nouvel utilisateur inscrit",
            )
            messages.success(request, "Votre compte a été créé avec succès.")
            return redirect("core:home")
    else:
        form = CustomUserCreationForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    """Page de profil de l'utilisateur connecté."""
    user = request.user
    recent_activities = ActivityLog.objects.filter(user=user)[:10]
    context = {
        "profile_user": user,
        "recent_activities": recent_activities,
    }
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit(request):
    """Modification du profil utilisateur."""
    if request.method == "POST":
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre profil a été mis à jour.")
            return redirect("accounts:profile")
    else:
        form = CustomUserChangeForm(instance=request.user)
    return render(request, "accounts/profile_edit.html", {"form": form})
