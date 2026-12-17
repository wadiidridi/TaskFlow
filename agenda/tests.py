"""Tests de l'application agenda (calendrier)."""

import json

from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from projects.models import Project
from tasks.models import Task

from .models import CalendarEvent


class AgendaTests(TestCase):
    """Endpoint JSON du calendrier et création d'événements."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="agenda@test.local", username="agenda",
            first_name="Agenda", last_name="Test",
            password="Secret123!", role="MEMBER",
        )
        project = Project.objects.create(
            name="Projet calendrier", project_manager=self.user
        )
        self.task = Task.objects.create(
            project=project, title="Tâche à date",
            due_date=date.today() + timedelta(days=5),
            created_by=self.user,
        )
        self.client.login(email="agenda@test.local", password="Secret123!")

    def test_events_api_returns_task_deadline(self):
        response = self.client.get(reverse("agenda:events"))
        self.assertEqual(response.status_code, 200)
        events = json.loads(response.content)
        self.assertTrue(any(e["type"] == "task" for e in events))
        self.assertTrue(any("Tâche à date" in e["title"] for e in events))

    def test_events_api_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("agenda:events"))
        self.assertEqual(response.status_code, 302)

    def test_calendar_page_renders(self):
        response = self.client.get(reverse("agenda:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nouvel événement")

    def test_create_manual_event(self):
        response = self.client.post(
            reverse("agenda:index"),
            {
                "title": "Réunion d'équipe",
                "description": "Point hebdo",
                "start_date": "2026-12-15T10:00",
                "end_date": "2026-12-15T11:00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            CalendarEvent.objects.filter(
                title="Réunion d'équipe", created_by=self.user
            ).exists()
        )
