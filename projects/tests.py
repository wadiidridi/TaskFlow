"""Tests de l'application projects (CRUD et permissions)."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tasks.models import Task

from .models import Project, ProjectMembership


class ProjectTests(TestCase):
    """Création, consultation et périmètre des projets."""

    def setUp(self):
        self.pm = User.objects.create_user(
            email="chef@test.local", username="chef",
            first_name="Chef", last_name="Projet",
            password="Secret123!", role="PM",
        )
        self.member = User.objects.create_user(
            email="simple@test.local", username="simple",
            first_name="Simple", last_name="Membre",
            password="Secret123!", role="MEMBER",
        )

    def test_project_create(self):
        self.client.login(email="chef@test.local", password="Secret123!")
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Nouveau projet",
                "description": "Description du projet",
                "status": "PLANNING",
                "priority": "MEDIUM",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Project.objects.filter(name="Nouveau projet").exists())

    def test_project_list_scoped(self):
        """Un membre ne voit pas un projet dont il n'est pas membre."""
        Project.objects.create(name="Projet visible", project_manager=self.pm)
        Project.objects.create(name="Projet masqué", project_manager=self.pm)
        self.client.login(email="simple@test.local", password="Secret123!")
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Projet masqué")

    def test_project_detail_shows_progress(self):
        project = Project.objects.create(
            name="Projet avec tâches", project_manager=self.pm
        )
        Task.objects.create(project=project, title="Terminée", status="DONE")
        Task.objects.create(project=project, title="Ouverte", status="TODO")
        ProjectMembership.objects.create(
            project=project, user=self.member, role="MEMBER"
        )
        self.client.login(email="simple@test.local", password="Secret123!")
        response = self.client.get(reverse("projects:detail", args=[project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Projet avec tâches")

    def test_member_can_be_added(self):
        project = Project.objects.create(name="Projet ajout", project_manager=self.pm)
        self.client.login(email="chef@test.local", password="Secret123!")
        response = self.client.post(
            reverse("projects:add_member", args=[project.pk]),
            {"user": self.member.pk, "role": "MEMBER"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            ProjectMembership.objects.filter(
                project=project, user=self.member
            ).exists()
        )


class ProjectManagerTests(TestCase):
    """Le chef de projet choisi dans le formulaire doit être respecté
    et le créateur ne doit pas apparaître comme membre automatiquement."""

    def setUp(self):
        self.creator = User.objects.create_user(
            email="creator@test.local", username="creator",
            first_name="Créateur", last_name="Test",
            password="Secret123!", role="ADMIN",
        )
        self.pm = User.objects.create_user(
            email="pm@test.local", username="pm",
            first_name="Pierre", last_name="Manager",
            password="Secret123!", role="PM",
        )

    def test_create_with_chosen_manager(self):
        """Le PM sélectionné devient chef de projet, le créateur n'est pas membre."""
        self.client.login(email="creator@test.local", password="Secret123!")
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Projet à PM choisi",
                "description": "PM choisi explicitement",
                "project_manager": self.pm.pk,
                "status": "PLANNING",
                "priority": "MEDIUM",
            },
        )
        self.assertEqual(response.status_code, 302)
        project = Project.objects.get(name="Projet à PM choisi")
        self.assertEqual(project.project_manager, self.pm)
        self.assertTrue(
            ProjectMembership.objects.filter(
                project=project, user=self.pm, role="MANAGER"
            ).exists()
        )
        # Le créateur n'apparaît PAS comme membre
        self.assertFalse(
            ProjectMembership.objects.filter(project=project, user=self.creator).exists()
        )
        self.assertEqual(ProjectMembership.objects.filter(project=project).count(), 1)

    def test_create_without_manager_defaults_to_creator(self):
        """Sans choix, le créateur devient chef de projet."""
        self.client.login(email="creator@test.local", password="Secret123!")
        self.client.post(
            reverse("projects:create"),
            {"name": "Projet par défaut", "status": "PLANNING", "priority": "MEDIUM"},
        )
        project = Project.objects.get(name="Projet par défaut")
        self.assertEqual(project.project_manager, self.creator)
        self.assertTrue(
            ProjectMembership.objects.filter(
                project=project, user=self.creator, role="MANAGER"
            ).exists()
        )

    def test_edit_changes_manager_and_syncs_memberships(self):
        """Changer de PM met à jour le projet et les memberships."""
        project = Project.objects.create(
            name="Projet à transférer", project_manager=self.creator
        )
        ProjectMembership.objects.create(
            project=project, user=self.creator, role="MANAGER"
        )
        self.client.login(email="creator@test.local", password="Secret123!")
        response = self.client.post(
            reverse("projects:edit", args=[project.pk]),
            {
                "name": "Projet à transférer",
                "project_manager": self.pm.pk,
                "status": "ACTIVE",
                "priority": "HIGH",
            },
        )
        self.assertEqual(response.status_code, 302)
        project.refresh_from_db()
        self.assertEqual(project.project_manager, self.pm)
        self.assertTrue(
            ProjectMembership.objects.filter(
                project=project, user=self.pm, role="MANAGER"
            ).exists()
        )
        # L'ancien PM devient membre simple
        self.assertTrue(
            ProjectMembership.objects.filter(
                project=project, user=self.creator, role="MEMBER"
            ).exists()
        )
        self.assertFalse(
            ProjectMembership.objects.filter(
                project=project, user=self.creator, role="MANAGER"
            ).exists()
        )

    def test_add_member_as_manager_updates_project(self):
        """Ajouter un utilisateur avec le rôle Manager en fait le chef de projet."""
        project = Project.objects.create(
            name="Projet promotion", project_manager=self.creator
        )
        ProjectMembership.objects.create(
            project=project, user=self.creator, role="MANAGER"
        )
        self.client.login(email="creator@test.local", password="Secret123!")
        self.client.post(
            reverse("projects:add_member", args=[project.pk]),
            {"user": self.pm.pk, "role": "MANAGER"},
        )
        project.refresh_from_db()
        self.assertEqual(project.project_manager, self.pm)
