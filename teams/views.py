from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q

from .models import Team, TeamMembership
from .forms import TeamForm, TeamMembershipForm


@login_required
def team_list(request):
    """Liste des équipes avec recherche (nb de membres pré-annoté : pas de N+1)."""
    query = request.GET.get("q", "")
    teams = Team.objects.annotate(member_count=Count("memberships"))
    if query:
        teams = teams.filter(Q(name__icontains=query) | Q(description__icontains=query))
    paginator = Paginator(teams, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(request, "teams/list.html", {
        "teams": page_obj,
        "page_obj": page_obj,
        "query": query,
    })


@login_required
def team_detail(request, pk):
    """Détail d'une équipe (membres préchargés, 1 seule requête pour la table)."""
    team = get_object_or_404(Team.objects.select_related("team_leader"), pk=pk)
    memberships = TeamMembership.objects.filter(team=team).select_related("user")
    member_count = memberships.count()
    is_member = memberships.filter(user=request.user).exists()
    is_leader = team.team_leader == request.user or (
        is_member
        and memberships.filter(user=request.user, role=TeamMembership.Role.LEADER).exists()
    )
    return render(request, "teams/detail.html", {
        "team": team,
        "memberships": memberships,
        "member_count": member_count,
        "is_member": is_member,
        "is_leader": is_leader,
    })


@login_required
def team_create(request):
    """Création d'équipe : le leader est celui choisi dans le formulaire
    (par défaut, le créateur si aucun leader sélectionné)."""
    if request.method == "POST":
        form = TeamForm(request.POST)
        if form.is_valid():
            team = form.save(commit=False)
            leader = form.cleaned_data.get("team_leader") or request.user
            team.team_leader = leader
            team.save()
            TeamMembership.objects.get_or_create(
                team=team, user=leader,
                defaults={"role": TeamMembership.Role.LEADER},
            )
            # Le créateur n'est PAS ajouté automatiquement comme membre :
            # seuls les membres choisis apparaissent dans l'équipe.
            # (Un admin garde toujours le droit de gérer l'équipe,
            # un créateur non-leader délègue la gestion au chef d'équipe.)
            messages.success(request, f"L'équipe '{team.name}' a été créée.")
            return redirect("teams:detail", pk=team.pk)
    else:
        form = TeamForm()
    return render(request, "teams/form.html", {"form": form, "title": "Créer une équipe"})


@login_required
def team_edit(request, pk):
    """Modification d'équipe (chef d'équipe ou admin uniquement).

    Si le chef d'équipe change, les memberships sont resynchronisés :
    l'ancien leader devient membre, le nouveau devient leader.
    """
    team = get_object_or_404(Team, pk=pk)
    is_leader = team.team_leader == request.user or \
        TeamMembership.objects.filter(team=team, user=request.user, role=TeamMembership.Role.LEADER).exists()
    if not (is_leader or request.user.is_administrator):
        messages.error(request, "Vous n'avez pas la permission de modifier cette équipe.")
        return redirect("teams:detail", pk=team.pk)
    if request.method == "POST":
        # Capturé AVANT is_valid() : Django écrit les champs nettoyés
        # directement dans l'instance pendant la validation du ModelForm.
        old_leader = team.team_leader
        form = TeamForm(request.POST, instance=team)
        if form.is_valid():
            team = form.save()
            new_leader = team.team_leader
            if new_leader != old_leader:
                if old_leader:
                    TeamMembership.objects.filter(
                        team=team, user=old_leader,
                        role=TeamMembership.Role.LEADER,
                    ).update(role=TeamMembership.Role.MEMBER)
                if new_leader:
                    membership, created = TeamMembership.objects.get_or_create(
                        team=team, user=new_leader,
                        defaults={"role": TeamMembership.Role.LEADER},
                    )
                    if not created and membership.role != TeamMembership.Role.LEADER:
                        membership.role = TeamMembership.Role.LEADER
                        membership.save()
            messages.success(request, f"L'équipe '{team.name}' a été modifiée.")
            return redirect("teams:detail", pk=team.pk)
    else:
        form = TeamForm(instance=team)
    return render(request, "teams/form.html", {"form": form, "team": team, "title": "Modifier l'équipe"})


@login_required
def team_delete(request, pk):
    """Suppression d'équipe (chef d'équipe ou admin uniquement)."""
    team = get_object_or_404(Team, pk=pk)
    is_leader = team.team_leader == request.user or \
        TeamMembership.objects.filter(team=team, user=request.user, role=TeamMembership.Role.LEADER).exists()
    if not (is_leader or request.user.is_administrator):
        messages.error(request, "Vous n'avez pas la permission de supprimer cette équipe.")
        return redirect("teams:detail", pk=team.pk)
    if request.method == "POST":
        team_name = team.name
        team.delete()
        messages.success(request, f"L'équipe '{team_name}' a été supprimée.")
        return redirect("teams:list")
    return render(request, "teams/confirm_delete.html", {"team": team, "type": "équipe"})


@login_required
def team_add_member(request, pk):
    """Ajouter un membre à l'équipe."""
    team = get_object_or_404(Team, pk=pk)
    is_leader = team.team_leader == request.user or \
        TeamMembership.objects.filter(team=team, user=request.user, role=TeamMembership.Role.LEADER).exists()
    if not (is_leader or request.user.is_administrator):
        messages.error(request, "Vous n'avez pas la permission d'ajouter des membres.")
        return redirect("teams:detail", pk=team.pk)
    if request.method == "POST":
        form = TeamMembershipForm(request.POST)
        if form.is_valid():
            membership = form.save(commit=False)
            membership.team = team
            if TeamMembership.objects.filter(team=team, user=membership.user).exists():
                messages.error(request, "Cet utilisateur est déjà membre de l'équipe.")
            else:
                membership.save()
                # Un membre ajouté comme Leader devient le chef d'équipe
                if membership.role == TeamMembership.Role.LEADER and \
                        team.team_leader != membership.user:
                    team.team_leader = membership.user
                    team.save(update_fields=["team_leader", "updated_date"])
                messages.success(request, f"{membership.user.get_full_name()} a été ajouté à l'équipe.")
            return redirect("teams:detail", pk=team.pk)
    else:
        form = TeamMembershipForm()
    return render(request, "teams/add_member.html", {"form": form, "team": team})


@login_required
def team_remove_member(request, pk, user_pk):
    """Retirer un membre de l'équipe."""
    team = get_object_or_404(Team, pk=pk)
    user_to_remove = get_object_or_404(TeamMembership.__class__._meta.get_field("user").related_model, pk=user_pk)
    is_leader = team.team_leader == request.user or \
        TeamMembership.objects.filter(team=team, user=request.user, role=TeamMembership.Role.LEADER).exists()
    if not (is_leader or request.user.is_administrator):
        messages.error(request, "Vous n'avez pas la permission de retirer des membres.")
        return redirect("teams:detail", pk=team.pk)
    membership = get_object_or_404(TeamMembership, team=team, user=user_to_remove)
    if request.method == "POST":
        membership.delete()
        messages.success(request, f"{user_to_remove.get_full_name()} a été retiré de l'équipe.")
        return redirect("teams:detail", pk=team.pk)
    return render(request, "teams/confirm_remove_member.html", {"team": team, "member": user_to_remove})
