"""Tests de l'application core (tableau de bord, recherche, landing)."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from projects.models import Project
from tasks.models import Task


class DashboardTests(TestCase):
    """Tableau de bord avec statistiques réelles."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="dash@test.local", username="dash",
            first_name="Dash", last_name="Board",
            password="Secret123!", role="ADMIN",
        )
        project = Project.objects.create(
            name="Projet dashboard", project_manager=self.user
        )
        Task.objects.create(project=project, title="Tâche A", status="DONE")
        Task.objects.create(project=project, title="Tâche B", status="TODO")

    def test_home_shows_dashboard_when_authenticated(self):
        """Le tableau de bord s'affiche après connexion."""
        self.client.login(email="dash@test.local", password="Secret123!")
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Gérez vos projets")

    def test_home_renders_real_stats(self):
        self.client.login(email="dash@test.local", password="Secret123!")
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Projet dashboard")

    def test_landing_is_public(self):
        """Un visiteur non connecté voit la page d'accueil publique."""
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Gérez vos projets")
        self.assertContains(response, 'href="/accounts/login/"')

    def test_search_returns_results(self):
        self.client.login(email="dash@test.local", password="Secret123!")
        response = self.client.get(reverse("core:search"), {"q": "dashboard"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Projet dashboard")

    def test_search_without_query(self):
        self.client.login(email="dash@test.local", password="Secret123!")
        response = self.client.get(reverse("core:search"))
        self.assertEqual(response.status_code, 200)

    def test_pages_render(self):
        self.client.login(email="dash@test.local", password="Secret123!")
        for url_name in [
            "tasks:board", "tasks:list", "projects:list",
            "teams:list", "agenda:index", "reports:index",
            "notifications:list",
        ]:
            response = self.client.get(reverse(url_name))
            self.assertEqual(
                response.status_code, 200, f"{url_name} a échoué"
            )
