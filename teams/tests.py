"""Tests de l'application teams."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Team, TeamMembership


class TeamTests(TestCase):
    """CRUD des équipes et gestion des membres."""

    def setUp(self):
        self.chef = User.objects.create_user(
            email="team_chef@test.local", username="team_chef",
            first_name="Chef", last_name="Equipe",
            password="Secret123!", role="PM",
        )

    def test_team_create(self):
        self.client.login(email="team_chef@test.local", password="Secret123!")
        response = self.client.post(
            reverse("teams:create"),
            {"name": "Équipe test", "description": "Une équipe de test"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Team.objects.filter(name="Équipe test").exists())

    def test_team_list_renders(self):
        Team.objects.create(name="Équipe affichée", team_leader=self.chef)
        self.client.login(email="team_chef@test.local", password="Secret123!")
        response = self.client.get(reverse("teams:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Équipe affichée")

    def test_add_member(self):
        team = Team.objects.create(name="Équipe membres", team_leader=self.chef)
        self.client.login(email="team_chef@test.local", password="Secret123!")
        response = self.client.post(
            reverse("teams:add_member", args=[team.pk]),
            {"user": self.chef.pk, "role": "MEMBER"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            TeamMembership.objects.filter(team=team, user=self.chef).exists()
        )


class TeamLeaderTests(TestCase):
    """Le chef d'équipe choisi dans le formulaire doit être respecté."""

    def setUp(self):
        self.creator = User.objects.create_user(
            email="creator@test.local", username="creator",
            first_name="Créateur", last_name="Test",
            password="Secret123!", role="ADMIN",
        )
        self.leader = User.objects.create_user(
            email="leader@test.local", username="leader",
            first_name="Léa", last_name="Leader",
            password="Secret123!", role="PM",
        )

    def test_create_with_chosen_leader(self):
        """Le leader sélectionné dans le formulaire devient chef d'équipe."""
        self.client.login(email="creator@test.local", password="Secret123!")
        response = self.client.post(
            reverse("teams:create"),
            {
                "name": "Équipe choisie",
                "description": "Leader choisi explicitement",
                "team_leader": self.leader.pk,
            },
        )
        self.assertEqual(response.status_code, 302)
        team = Team.objects.get(name="Équipe choisie")
        self.assertEqual(team.team_leader, self.leader)
        self.assertTrue(
            TeamMembership.objects.filter(
                team=team, user=self.leader, role="LEADER"
            ).exists()
        )
        # Le créateur n'apparaît PAS comme membre : seul le leader choisi est membre
        self.assertFalse(
            TeamMembership.objects.filter(team=team, user=self.creator).exists()
        )
        self.assertEqual(TeamMembership.objects.filter(team=team).count(), 1)

    def test_create_without_leader_defaults_to_creator(self):
        """Sans choix, le créateur devient leader (comportement historique)."""
        self.client.login(email="creator@test.local", password="Secret123!")
        self.client.post(
            reverse("teams:create"),
            {"name": "Équipe par défaut", "description": ""},
        )
        team = Team.objects.get(name="Équipe par défaut")
        self.assertEqual(team.team_leader, self.creator)
        self.assertTrue(
            TeamMembership.objects.filter(
                team=team, user=self.creator, role="LEADER"
            ).exists()
        )

    def test_edit_changes_leader_and_syncs_memberships(self):
        """Changer le leader met à jour team_leader et les memberships."""
        team = Team.objects.create(name="Équipe à transférer", team_leader=self.creator)
        TeamMembership.objects.create(team=team, user=self.creator, role="LEADER")
        self.client.login(email="creator@test.local", password="Secret123!")
        response = self.client.post(
            reverse("teams:edit", args=[team.pk]),
            {
                "name": "Équipe à transférer",
                "description": "",
                "team_leader": self.leader.pk,
            },
        )
        self.assertEqual(response.status_code, 302)
        team.refresh_from_db()
        self.assertEqual(team.team_leader, self.leader)
        self.assertTrue(
            TeamMembership.objects.filter(
                team=team, user=self.leader, role="LEADER"
            ).exists()
        )
        # L'ancien leader est devenu membre simple
        self.assertTrue(
            TeamMembership.objects.filter(
                team=team, user=self.creator, role="MEMBER"
            ).exists()
        )
        self.assertFalse(
            TeamMembership.objects.filter(
                team=team, user=self.creator, role="LEADER"
            ).exists()
        )

    def test_add_member_as_leader_updates_team(self):
        """Ajouter un utilisateur avec le rôle Leader en fait le chef d'équipe."""
        team = Team.objects.create(name="Équipe promotion", team_leader=self.creator)
        TeamMembership.objects.create(team=team, user=self.creator, role="LEADER")
        self.client.login(email="creator@test.local", password="Secret123!")
        self.client.post(
            reverse("teams:add_member", args=[team.pk]),
            {"user": self.leader.pk, "role": "LEADER"},
        )
        team.refresh_from_db()
        self.assertEqual(team.team_leader, self.leader)

    def test_detail_page_renders_with_stats(self):
        """La page détail affiche le bon nombre de membres."""
        team = Team.objects.create(name="Équipe affichage", team_leader=self.creator)
        TeamMembership.objects.create(team=team, user=self.creator, role="LEADER")
        TeamMembership.objects.create(team=team, user=self.leader, role="MEMBER")
        self.client.login(email="creator@test.local", password="Secret123!")
        response = self.client.get(reverse("teams:detail", args=[team.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Membres <span class=\"text-muted\">(2)</span>")
        self.assertContains(response, "Chef d'équipe")
        self.assertContains(response, "Léa")
