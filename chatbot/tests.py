"""Tests de l'assistant IA TaskFlow.

L'appel au modèle NVIDIA est systématiquement mocké : aucun crédit API
n'est consommé par la suite de tests.
"""

import json
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from projects.models import Project, ProjectMembership
from tasks.models import Task

from .models import ChatConversation, ChatMessage
from .services import AIConfigError, AIRequestError, missing_settings
from .services.context import build_context, render_context
from .services.llm import _extract_content

TODAY = timezone.now().date()


def make_user(email, role="MEMBER", **kwargs):
    return User.objects.create_user(
        email=email,
        username=email.split("@")[0],
        first_name=kwargs.pop("first_name", "Test"),
        last_name=kwargs.pop("last_name", "User"),
        password="Secret123!",
        role=role,
        **kwargs,
    )


class ChatPageTests(TestCase):
    """Accès à la page de l'assistant."""

    def setUp(self):
        self.user = make_user("chat@test.local")

    def test_login_required(self):
        response = self.client.get(reverse("chatbot:assistant"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_page_renders_for_authenticated_user(self):
        self.client.login(email="chat@test.local", password="Secret123!")
        response = self.client.get(reverse("chatbot:assistant"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "TaskFlow AI Assistant")
        self.assertContains(response, "chatForm")
        self.assertContains(response, "/assistant/send/")

    def test_suggested_questions_present(self):
        self.client.login(email="chat@test.local", password="Secret123!")
        response = self.client.get(reverse("chatbot:assistant"))
        self.assertContains(response, "Quels projets sont en retard ?")
        self.assertContains(response, "Qui a le plus de tâches assignées ?")

    def test_missing_configuration_is_explained(self):
        """Sans clé API, la page indique précisément ce qui manque."""
        self.client.login(email="chat@test.local", password="Secret123!")
        with override_settings(AI_API_KEY="", AI_MODEL=""):
            response = self.client.get(reverse("chatbot:assistant"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "NVIDIA_API_KEY")
        self.assertContains(response, "NVIDIA_MODEL")
        self.assertContains(response, "Assistant IA non configuré")


class DataContextTests(TestCase):
    """Les données envoyées au modèle sont réelles et limitées au périmètre."""

    def setUp(self):
        self.pm = make_user("pm@test.local", role="PM", first_name="Marie",
                            last_name="Dupont")
        self.member = make_user("membre@test.local", first_name="Lucas",
                                last_name="Martin")
        self.outsider = make_user("intrus@test.local")

        self.late_project = Project.objects.create(
            name="Projet en retard",
            project_manager=self.pm,
            deadline=TODAY - timedelta(days=5),
            status="ACTIVE",
        )
        ProjectMembership.objects.create(
            project=self.late_project, user=self.member, role="MEMBER"
        )

        self.done_project = Project.objects.create(
            name="Projet terminé mais dépassé",
            project_manager=self.pm,
            deadline=TODAY - timedelta(days=10),
            status="COMPLETED",
        )
        ProjectMembership.objects.create(
            project=self.done_project, user=self.member, role="MEMBER"
        )

        self.hidden_project = Project.objects.create(
            name="Projet secret",
            project_manager=self.outsider,
            deadline=TODAY - timedelta(days=3),
            status="ACTIVE",
        )
        ProjectMembership.objects.create(
            project=self.hidden_project, user=self.outsider, role="MANAGER"
        )

    def test_delayed_project_detected(self):
        """Un projet avec échéance passée et non terminé est en retard."""
        context = build_context(self.member)
        names = [p["name"] for p in context["projets"]["en_retard_detail"]]
        self.assertIn("Projet en retard", names)

    def test_finished_project_not_delayed(self):
        """Un projet TERMINÉ avec échéance passée n'est pas en retard."""
        context = build_context(self.member)
        names = [p["name"] for p in context["projets"]["en_retard_detail"]]
        self.assertNotIn("Projet terminé mais dépassé", names)
        self.assertEqual(context["projets"]["en_retard"], 1)

    def test_hidden_project_never_in_context(self):
        """Aucune donnée d'un projet inaccessible n'apparaît."""
        context = build_context(self.member)
        rendered = render_context(context)
        self.assertNotIn("Projet secret", rendered)
        self.assertEqual(
            context["projets"]["total"],
            Project.objects.filter(
                memberships__user=self.member
            ).distinct().count(),
        )

    def test_urgent_tasks_detection(self):
        Task.objects.create(
            project=self.late_project, title="Tâche en retard",
            status="TODO", due_date=TODAY - timedelta(days=2),
            created_by=self.pm, assigned_to=self.member,
        )
        Task.objects.create(
            project=self.late_project, title="Tâche critique",
            status="IN_PROGRESS", priority="CRITICAL",
            due_date=TODAY + timedelta(days=20),
            created_by=self.pm, assigned_to=self.member,
        )
        Task.objects.create(
            project=self.late_project, title="Tâche calme",
            status="TODO", priority="LOW",
            due_date=TODAY + timedelta(days=40),
            created_by=self.pm, assigned_to=self.member,
        )
        context = build_context(self.member)
        titles = [t["title"] for t in context["taches"]["urgent"]]
        self.assertIn("Tâche en retard", titles)
        self.assertIn("Tâche critique", titles)
        self.assertNotIn("Tâche calme", titles)

    def test_my_assigned_tasks_and_overdue_count(self):
        Task.objects.create(
            project=self.late_project, title="À moi",
            status="TODO", due_date=TODAY - timedelta(days=1),
            created_by=self.pm, assigned_to=self.member,
        )
        context = build_context(self.member)
        self.assertEqual(context["taches"]["en_retard"], 1)
        titles = [t["title"] for t in context["taches"]["assignees_moi"]]
        self.assertIn("À moi", titles)

    def test_team_workload_calculation(self):
        """Le nombre de tâches assignées par membre vient de la base."""
        for index in range(3):
            Task.objects.create(
                project=self.late_project, title=f"PM {index}",
                status="TODO", created_by=self.pm, assigned_to=self.pm,
            )
        Task.objects.create(
            project=self.late_project, title="Membre 0",
            status="DONE", created_by=self.pm, assigned_to=self.member,
        )
        context = build_context(self.member)
        workload = {row["name"]: row for row in context["charge_par_membre"]}
        self.assertIn("Marie Dupont", workload)
        self.assertEqual(workload["Marie Dupont"]["assigned_tasks"], 3)
        self.assertEqual(workload["Lucas Martin"]["assigned_tasks"], 1)
        self.assertEqual(workload["Lucas Martin"]["done_tasks"], 1)
        # Tri décroissant par charge
        self.assertEqual(
            context["charge_par_membre"][0]["name"], "Marie Dupont"
        )

    def test_progress_and_project_summary(self):
        Task.objects.create(project=self.late_project, title="Finie",
                            status="DONE", created_by=self.pm)
        Task.objects.create(project=self.late_project, title="Ouverte",
                            status="TODO", created_by=self.pm)
        context = build_context(self.member)
        summary = [
            p for p in context["projets"]["resume"]
            if p["name"] == "Projet en retard"
        ][0]
        self.assertEqual(summary["progress_percent"], 50.0)
        self.assertEqual(summary["tasks_total"], 2)
        self.assertEqual(summary["tasks_done"], 1)
        self.assertEqual(summary["manager"], "Marie Dupont")

    def test_upcoming_deadlines(self):
        Task.objects.create(
            project=self.late_project, title="Cette semaine",
            status="TODO", due_date=TODAY + timedelta(days=2),
            created_by=self.pm, assigned_to=self.member,
        )
        context = build_context(self.member)
        titles = [d["title"] for d in context["echeances_7_jours"]]
        self.assertIn("Cette semaine", titles)


class SendChatTests(TestCase):
    """Envoi de question / réception de réponse (modèle mocké)."""

    def setUp(self):
        self.user = make_user("send@test.local")
        self.other = make_user("autre@test.local")
        self.client.login(email="send@test.local", password="Secret123!")

    def _post(self, payload):
        return self.client.post(
            reverse("chatbot:send"),
            data=json.dumps(payload),
            content_type="application/json",
        )

    @mock.patch("chatbot.views.ask_nemotron")
    def test_new_conversation_is_created_and_answered(self, fake_ai):
        fake_ai.return_value = "Vous avez 2 projets en retard."
        response = self._post({"message": "Quels projets sont en retard ?"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("conversation_id", data)
        self.assertEqual(data["reply"], "Vous avez 2 projets en retard.")

        conversation = ChatConversation.objects.get(pk=data["conversation_id"])
        self.assertEqual(conversation.user, self.user)
        self.assertEqual(conversation.messages.count(), 2)
        self.assertEqual(
            conversation.messages.filter(role="user").first().content,
            "Quels projets sont en retard ?",
        )
        self.assertEqual(conversation.title, "Quels projets sont en retard ?")

    @mock.patch("chatbot.views.ask_nemotron")
    def test_context_sent_to_ai_comes_from_server(self, fake_ai):
        """Le contexte est construit côté serveur, jamais par le navigateur."""
        fake_ai.return_value = "ok"
        self._post({"message": "Résume mes projets"})
        prompt = fake_ai.call_args[0][0][-1]["content"]
        self.assertIn("CONTEXTE DE DONNÉES VÉRIFIÉ", prompt)
        self.assertIn("Résume mes projets", prompt)

    @mock.patch("chatbot.views.ask_nemotron")
    def test_existing_conversation_appends_messages(self, fake_ai):
        fake_ai.return_value = "Réponse 1"
        first = self._post({"message": "Première question"}).json()
        fake_ai.return_value = "Réponse 2"
        second = self._post({
            "message": "Seconde question",
            "conversation_id": first["conversation_id"],
        })
        self.assertEqual(second.status_code, 200)
        conversation = ChatConversation.objects.get(
            pk=first["conversation_id"]
        )
        self.assertEqual(conversation.messages.count(), 4)

    @mock.patch("chatbot.views.ask_nemotron")
    def test_ai_failure_returns_friendly_error(self, fake_ai):
        fake_ai.side_effect = AIRequestError(
            "Le service IA NVIDIA rencontre une erreur serveur (503)."
        )
        response = self._post({"message": "Une question"})
        self.assertEqual(response.status_code, 502)
        self.assertIn("erreur serveur", response.json()["error"])
        # Rien n'a été créé (rollback)
        self.assertEqual(ChatConversation.objects.count(), 0)

    @mock.patch("chatbot.views.ask_nemotron")
    def test_missing_configuration_returns_503(self, fake_ai):
        fake_ai.side_effect = AIConfigError(
            "L'assistant IA n'est pas configuré. Ajoutez : NVIDIA_API_KEY."
        )
        response = self._post({"message": "Une question"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("configuré", response.json()["error"])
        self.assertEqual(ChatConversation.objects.count(), 0)

    def test_empty_message_rejected(self):
        response = self._post({"message": "   "})
        self.assertEqual(response.status_code, 400)

    def test_too_long_message_rejected(self):
        response = self._post({"message": "x" * 2500})
        self.assertEqual(response.status_code, 400)

    def test_invalid_json_rejected(self):
        response = self.client.post(
            reverse("chatbot:send"),
            data="pas du json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @mock.patch("chatbot.views.ask_nemotron")
    def test_cannot_use_another_users_conversation(self, fake_ai):
        fake_ai.return_value = "ok"
        foreign = ChatConversation.objects.create(
            user=self.other, title="Privée"
        )
        response = self._post({
            "message": "Question",
            "conversation_id": foreign.pk,
        })
        self.assertEqual(response.status_code, 404)
        self.assertEqual(foreign.messages.count(), 0)


class ConversationHistoryTests(TestCase):
    """Historique et propriété des conversations."""

    def setUp(self):
        self.user = make_user("owner@test.local")
        self.other = make_user("other@test.local")
        self.client.login(email="owner@test.local", password="Secret123!")
        self.conversation = ChatConversation.objects.create(
            user=self.user, title="Ma conversation"
        )
        ChatMessage.objects.create(
            conversation=self.conversation,
            role=ChatMessage.Role.USER,
            content="Bonjour",
        )

    def test_history_lists_only_own_conversations(self):
        ChatConversation.objects.create(user=self.other, title="Autrui")
        response = self.client.get(reverse("chatbot:assistant"))
        self.assertContains(response, "Ma conversation")
        self.assertNotContains(response, "Autrui")

    def test_opening_foreign_conversation_is_404(self):
        foreign = ChatConversation.objects.create(
            user=self.other, title="Secret"
        )
        response = self.client.get(
            reverse("chatbot:conversation", args=[foreign.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_own_conversation_opens(self):
        response = self.client.get(
            reverse("chatbot:conversation", args=[self.conversation.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bonjour")

    def test_delete_own_conversation(self):
        response = self.client.post(
            reverse("chatbot:delete", args=[self.conversation.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertFalse(ChatConversation.objects.filter(
            pk=self.conversation.pk
        ).exists())

    def test_delete_foreign_conversation_is_404(self):
        foreign = ChatConversation.objects.create(
            user=self.other, title="Secret"
        )
        response = self.client.post(
            reverse("chatbot:delete", args=[foreign.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(ChatConversation.objects.filter(pk=foreign.pk).exists())


class LLMClientTests(TestCase):
    """Comportement du client NVIDIA (sans réseau)."""

    def test_missing_settings_reported(self):
        with override_settings(AI_API_KEY="", AI_MODEL=""):
            self.assertEqual(
                missing_settings(), ["NVIDIA_API_KEY", "NVIDIA_MODEL"]
            )

    def test_configured(self):
        from .services.llm import is_configured

        with override_settings(AI_API_KEY="nvapi-x", AI_MODEL="nvidia/test"):
            self.assertTrue(is_configured())

    def test_invalid_json_raises(self):
        with self.assertRaises(AIRequestError):
            _extract_content("ce n'est pas du json")

    def test_missing_choices_raises(self):
        with self.assertRaises(AIRequestError):
            _extract_content(json.dumps({"choices": []}))

    def test_empty_content_raises(self):
        with self.assertRaises(AIRequestError):
            _extract_content(
                json.dumps({"choices": [{"message": {"content": "  "}}]})
            )

    def test_valid_content_returned(self):
        content = _extract_content(
            json.dumps({"choices": [{"message": {"content": " Bonjour ! "}}]})
        )
        self.assertEqual(content, "Bonjour !")

    @override_settings(
        AI_API_KEY="", AI_MODEL="", AI_API_BASE="https://integrate.api.nvidia.com/v1"
    )
    def test_ask_without_key_raises_config_error(self):
        from .services.llm import ask_nemotron

        with self.assertRaises(AIConfigError) as ctx:
            ask_nemotron([{"role": "user", "content": "salut"}])
        self.assertIn("NVIDIA_API_KEY", str(ctx.exception))


class ExistingFeaturesRegressionTests(TestCase):
    """Vérifie que l'ajout du chatbot n'a rien cassé."""

    def setUp(self):
        self.user = make_user("regress@test.local", role="ADMIN")
        self.client.login(email="regress@test.local", password="Secret123!")

    def test_main_pages_still_work(self):
        for url_name in [
            "core:home", "tasks:board", "tasks:list", "projects:list",
            "teams:list", "agenda:index", "reports:index",
            "notifications:list", "chatbot:assistant",
        ]:
            response = self.client.get(reverse(url_name))
            self.assertEqual(
                response.status_code, 200, f"{url_name} a échoué"
            )
