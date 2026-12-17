"""Modèles de conversation de l'assistant IA TaskFlow."""

from django.db import models
from django.conf import settings


class ChatConversation(models.Model):
    """Une conversation entre un utilisateur et l'assistant IA.

    Chaque conversation appartient à un seul utilisateur authentifié.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_conversations",
    )
    title = models.CharField(max_length=200, default="Nouvelle conversation")
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Conversation IA"
        verbose_name_plural = "Conversations IA"
        ordering = ["-updated_date"]
        indexes = [
            models.Index(fields=["user", "-updated_date"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.user.email})"


class ChatMessage(models.Model):
    """Un message d'une conversation (utilisateur ou assistant)."""

    class Role(models.TextChoices):
        USER = "user", "Utilisateur"
        ASSISTANT = "assistant", "Assistant"

    conversation = models.ForeignKey(
        ChatConversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField()
    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Message IA"
        verbose_name_plural = "Messages IA"
        ordering = ["created_date"]
        indexes = [
            models.Index(fields=["conversation", "created_date"]),
        ]

    def __str__(self):
        return f"[{self.role}] {self.content[:50]}"
