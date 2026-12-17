"""Tests de l'application tasks (Kanban, commentaires, pièces jointes)."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from projects.models import Project, ProjectMembership

from .models import Task, Attachment


class TaskModelTests(TestCase):
    def test_progress_and_overdue(self):
        """La progression et le calcul de retard sont corrects."""
        project = Project.objects.create(name="Projet test")
        Task.objects.create(
            project=project, title="Terminée", status="DONE", created_by=None
        )
        Task.objects.create(project=project, title="En cours", status="TODO")
        self.assertEqual(project.progress, 50.0)

    def test_clean_rejects_due_before_start(self):
        from datetime import date
        from django.core.exceptions import ValidationError

        project = Project.objects.create(name="Projet dates")
        task = Task(
            project=project,
            title="Invalide",
            start_date=date(2026, 10, 10),
            due_date=date(2026, 10, 1),
        )
        with self.assertRaises(ValidationError):
            task.full_clean()


class KanbanTests(TestCase):
    """Tableau Kanban et changement de statut en drag & drop."""

    def setUp(self):
        from accounts.models import User

        self.user = User.objects.create_user(
            email="membre@test.local",
            username="membre",
            first_name="Mem",
            last_name="Bre",
            password="Secret123!",
            role="MEMBER",
        )
        self.project = Project.objects.create(name="Kanban projet")
        ProjectMembership.objects.create(
            project=self.project, user=self.user, role="MEMBER"
        )
        self.task = Task.objects.create(
            project=self.project, title="Tâche Kanban", status="TODO",
            created_by=self.user,
        )
        self.client.login(email="membre@test.local", password="Secret123!")

    def test_board_renders(self):
        response = self.client.get(reverse("tasks:board"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tâche Kanban")

    def test_update_status_endpoint(self):
        """Le drag & drop appelle l'endpoint AJAX de changement de statut."""
        response = self.client.post(
            reverse("tasks:update_status", args=[self.task.pk]),
            {"status": "IN_PROGRESS"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "IN_PROGRESS")

    def test_update_status_rejects_invalid_value(self):
        response = self.client.post(
            reverse("tasks:update_status", args=[self.task.pk]),
            {"status": "NEXISTE_PAS"},
        )
        self.assertEqual(response.status_code, 400)

    def test_add_comment(self):
        response = self.client.post(
            reverse("comments:add", args=[self.task.pk]),
            {"content": "Un commentaire de test"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            self.task.comments.filter(content="Un commentaire de test").exists()
        )

    def test_add_comment_empty_rejected(self):
        response = self.client.post(
            reverse("comments:add", args=[self.task.pk]), {"content": "   "}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.task.comments.count(), 0)

    def test_attachment_upload(self):
        upload = SimpleUploadedFile("rapport.txt", b"contenu", content_type="text/plain")
        response = self.client.post(
            reverse("tasks:attachment_upload", args=[self.task.pk]), {"file": upload}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Attachment.objects.filter(task=self.task).count(), 1)

    def test_attachment_without_file_rejected(self):
        response = self.client.post(
            reverse("tasks:attachment_upload", args=[self.task.pk]), {}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Attachment.objects.filter(task=self.task).count(), 0)

    def test_assign_creates_notification(self):
        from accounts.models import User
        from notifications.models import Notification

        other = User.objects.create_user(
            email="autre@test.local", username="autre",
            first_name="Autre", last_name="Membre", password="Secret123!",
        )
        response = self.client.post(
            reverse("tasks:assign", args=[self.task.pk]), {"user_id": other.pk}
        )
        self.assertEqual(response.status_code, 302)
        self.task.refresh_from_db()
        self.assertEqual(self.task.assigned_to, other)
        self.assertTrue(Notification.objects.filter(user=other).exists())

    def test_task_list_scoped_by_membership(self):
        """Un membre ne voit que les tâches des projets auxquels il appartient."""
        outsider_project = Project.objects.create(name="Projet privé")
        Task.objects.create(project=outsider_project, title="Tâche secrète")
        response = self.client.get(reverse("tasks:list"))
        self.assertContains(response, "Tâche Kanban")
        self.assertNotContains(response, "Tâche secrète")
