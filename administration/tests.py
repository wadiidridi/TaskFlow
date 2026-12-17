"""Tests de l'application administration (back-office customisé)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AdministrationTests(TestCase):
    """Accès, statistiques et CRUD utilisateurs de /administration/."""

    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.local",
            username="admin",
            first_name="Admin",
            last_name="Test",
            password="Secret123!",
            role="ADMIN",
        )
        self.member = User.objects.create_user(
            email="membre@test.local",
            username="membre",
            first_name="Membre",
            last_name="Test",
            password="Secret123!",
            role="MEMBER",
        )

    # --- Accès ---

    def test_dashboard_requires_authentication(self):
        """Anonyme -> redirection vers la connexion."""
        response = self.client.get(reverse("administration:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_non_admin_redirected_home(self):
        """Un membre est redirigé vers le tableau de bord avec un message d'erreur."""
        self.client.login(email="membre@test.local", password="Secret123!")
        for url_name in ("dashboard", "users", "user_create"):
            response = self.client.get(reverse(f"administration:{url_name}"))
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.url, "/")

    def test_admin_sees_dashboard_with_stats(self):
        """L'admin voit la page et les statistiques."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.get(reverse("administration:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Administration")
        self.assertContains(response, "Utilisateurs")
        self.assertContains(response, str(User.objects.count()))

    # --- Liste et recherche ---

    def test_users_list_search(self):
        """La recherche filtre par email/nom."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.get(reverse("administration:users") + "?q=membre")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "membre@test.local")
        self.assertNotContains(response, "admin@test.local")

    def test_users_list_role_filter(self):
        """Le filtre rôle ne retourve que le rôle demandé."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.get(reverse("administration:users") + "?role=MEMBER")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "membre@test.local")
        self.assertNotContains(response, "admin@test.local")

    # --- Création ---

    def test_create_member_user(self):
        """Création d'un membre : mot de passe haché, pas d'accès admin."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_create"),
            {
                "username": "nouveau",
                "email": "nouveau@test.local",
                "first_name": "Nouveau",
                "last_name": "Utilisateur",
                "role": "MEMBER",
                "is_active": "on",
                "password": "Volcano7294$un",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="nouveau@test.local")
        self.assertTrue(user.check_password("Volcano7294$un"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_admin_user_gets_staff_access(self):
        """Créer un Administrator donne is_staff/is_superuser (accès /admin/)."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_create"),
            {
                "username": "chef",
                "email": "chef@test.local",
                "first_name": "Chef",
                "last_name": "Projet",
                "role": "ADMIN",
                "is_active": "on",
                "password": "Volcano7294$un",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="chef@test.local")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_create_user_requires_password(self):
        """Sans mot de passe à la création, le formulaire est refusé."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_create"),
            {
                "username": "sansmdp",
                "email": "sansmdp@test.local",
                "first_name": "Sans",
                "last_name": "Motdepasse",
                "role": "MEMBER",
                "is_active": "on",
                "password": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="sansmdp@test.local").exists())

    def test_create_duplicate_email_rejected(self):
        """Un email déjà utilisé est refusé."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_create"),
            {
                "username": "copie",
                "email": "membre@test.local",
                "first_name": "Copie",
                "last_name": "Test",
                "role": "MEMBER",
                "is_active": "on",
                "password": "Volcano7294$un",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(email="membre@test.local").count(), 1)

    # --- Modification ---

    def test_edit_user_keeps_password_when_blank(self):
        """Mot de passe vide à la modification = on conserve l'ancien."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_edit", args=[self.member.pk]),
            {
                "username": "membre",
                "email": "membre@test.local",
                "first_name": "Membre",
                "last_name": "Modifie",
                "role": "MEMBER",
                "is_active": "on",
                "password": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.member.refresh_from_db()
        self.assertEqual(self.member.last_name, "Modifie")
        self.assertTrue(self.member.check_password("Secret123!"))

    def test_edit_role_updates_staff_flags(self):
        """Passer un membre en Administrator active l'accès admin (et l'inverse)."""
        self.client.login(email="admin@test.local", password="Secret123!")
        self.client.post(
            reverse("administration:user_edit", args=[self.member.pk]),
            {
                "username": "membre",
                "email": "membre@test.local",
                "first_name": "Membre",
                "last_name": "Test",
                "role": "ADMIN",
                "is_active": "on",
                "password": "",
            },
        )
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_staff)
        self.assertTrue(self.member.is_superuser)

        # Et un admin repassé membre perd l'accès
        self.client.post(
            reverse("administration:user_edit", args=[self.admin.pk]),
            {
                "username": "admin",
                "email": "admin@test.local",
                "first_name": "Admin",
                "last_name": "Test",
                "role": "MEMBER",
                "is_active": "on",
                "password": "",
            },
        )
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_staff)
        self.assertFalse(self.admin.is_superuser)

    def test_edit_sets_password_when_provided(self):
        """Un nouveau mot de passe saisi est bien haché."""
        self.client.login(email="admin@test.local", password="Secret123!")
        self.client.post(
            reverse("administration:user_edit", args=[self.member.pk]),
            {
                "username": "membre",
                "email": "membre@test.local",
                "first_name": "Membre",
                "last_name": "Test",
                "role": "MEMBER",
                "is_active": "on",
                "password": "NouveauMotDePasse9!",
            },
        )
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password("NouveauMotDePasse9!"))

    # --- Suppression ---

    def test_delete_user(self):
        """La suppression retire l'utilisateur de la base."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_delete", args=[self.member.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.member.pk).exists())

    def test_cannot_delete_own_account(self):
        """L'admin ne peut pas supprimer son propre compte."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.post(
            reverse("administration:user_delete", args=[self.admin.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_delete_confirmation_page_shows_user(self):
        """La page de confirmation affiche l'email de l'utilisateur ciblé."""
        self.client.login(email="admin@test.local", password="Secret123!")
        response = self.client.get(
            reverse("administration:user_delete", args=[self.member.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "membre@test.local")
