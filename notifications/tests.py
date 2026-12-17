"""Tests de l'application notifications."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Notification


class NotificationTests(TestCase):
    """Cloche de notifications, marquage comme lu."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="notif@test.local", username="notif",
            first_name="Notif", last_name="Test",
            password="Secret123!", role="MEMBER",
        )
        self.notif = Notification.objects.create(
            user=self.user,
            title="Tâche assignée",
            message="Vous avez une nouvelle tâche",
            type=Notification.Type.TASK_ASSIGNED,
        )
        self.client.login(email="notif@test.local", password="Secret123!")

    def test_list_shows_own_notifications(self):
        response = self.client.get(reverse("notifications:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tâche assignée")

    def test_mark_read(self):
        response = self.client.post(
            reverse("notifications:mark_read", args=[self.notif.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.notif.refresh_from_db()
        self.assertTrue(self.notif.is_read)

    def test_mark_read_of_another_user_is_404(self):
        other = User.objects.create_user(
            email="autre_notif@test.local", username="autre_notif",
            password="Secret123!",
        )
        foreign = Notification.objects.create(
            user=other, title="Privé", message="Privé",
            type=Notification.Type.NEW_COMMENT,
        )
        response = self.client.post(
            reverse("notifications:mark_read", args=[foreign.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_mark_all_read(self):
        Notification.objects.create(
            user=self.user, title="Encore une", message="...",
            type=Notification.Type.TASK_STATUS,
        )
        response = self.client.post(reverse("notifications:mark_all_read"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Notification.objects.filter(user=self.user, is_read=False).count(), 0
        )

    def test_bell_in_navbar_links_to_list(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'href="/notifications/"')
