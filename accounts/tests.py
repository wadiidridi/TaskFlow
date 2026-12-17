"""Tests de l'application accounts (authentification et inscription)."""

from django.test import TestCase
from django.urls import reverse

from .models import User


class AuthenticationTests(TestCase):
    """Inscription, connexion et redirections."""

    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.local",
            username="admin",
            first_name="Admin",
            last_name="Test",
            password="Secret123!",
            role="ADMIN",
        )

    def test_register_creates_user_and_logs_in(self):
        """L'inscription crée l'utilisateur et le connecte."""
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "nouveau",
                "email": "nouveau@test.local",
                "first_name": "Nouveau",
                "last_name": "Utilisateur",
                "role": "MEMBER",
                "password1": "Volcano7294$un",
                "password2": "Volcano7294$un",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="nouveau@test.local").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_register_rejects_short_password(self):
        """Un mot de passe faible est refusé."""
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "faible",
                "email": "faible@test.local",
                "first_name": "Faible",
                "last_name": "Motdepasse",
                "role": "MEMBER",
                "password1": "123",
                "password2": "123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="faible@test.local").exists())

    def test_register_admin_gets_staff_access(self):
        """Un inscrit de rôle Administrator peut accéder à /admin/ (menu Administration)."""
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "chef",
                "email": "chef@test.local",
                "first_name": "Chef",
                "last_name": "Projet",
                "role": "ADMIN",
                "password1": "Volcano7294$un",
                "password2": "Volcano7294$un",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="chef@test.local")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_register_member_is_not_staff(self):
        """Un inscrit de rôle Team Member n'accède pas à /admin/."""
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "membre",
                "email": "membre@test.local",
                "first_name": "Membre",
                "last_name": "Equipe",
                "role": "MEMBER",
                "password1": "Volcano7294$un",
                "password2": "Volcano7294$un",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="membre@test.local")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_login_with_email_and_redirects_home(self):
        """La connexion se fait avec l'email et renvoie au tableau de bord."""
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "admin@test.local", "password": "Secret123!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/")

    def test_login_wrong_password_rejected(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "admin@test.local", "password": "mauvais"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_requires_authentication(self):
        """Le profil est inaccessible sans connexion."""
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_profile_shows_user_data(self):
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "admin@test.local")
