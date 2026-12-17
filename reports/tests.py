"""Tests de l'application reports (statistiques et exports)."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from projects.models import Project
from tasks.models import Task


class ReportsTests(TestCase):
    """Pages de rapports et exports Excel / PDF."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="pm@test.local", username="pm",
            first_name="Chef", last_name="Projet",
            password="Secret123!", role="PM",
        )
        project = Project.objects.create(
            name="Projet rapport", project_manager=self.user
        )
        Task.objects.create(
            project=project, title="Tâche faite", status="DONE", created_by=self.user
        )
        Task.objects.create(
            project=project, title="Tâche ouverte", status="TODO", created_by=self.user
        )
        self.client.login(email="pm@test.local", password="Secret123!")

    def test_index_shows_real_kpis(self):
        response = self.client.get(reverse("reports:index"))
        self.assertEqual(response.status_code, 200)
        # 1 projet, 2 tâches, 1 terminée → 50 %
        self.assertContains(response, "50%")

    def test_projects_report(self):
        response = self.client.get(reverse("reports:projects"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Projet rapport")

    def test_tasks_report(self):
        response = self.client.get(reverse("reports:tasks"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tâche faite")

    def test_excel_export(self):
        response = self.client.get(reverse("reports:export_excel"))
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "spreadsheetml", response["Content-Type"]
        )
        # Un fichier .xlsx commence par les octets "PK"
        self.assertEqual(response.content[:2], b"PK")
        self.assertIn("taskflow_rapport_", response["Content-Disposition"])

    def test_pdf_export(self):
        response = self.client.get(reverse("reports:export_pdf"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_reports_require_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:index"))
        self.assertEqual(response.status_code, 302)
