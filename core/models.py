from django.db import models
from django.conf import settings


class ActivityLog(models.Model):
    """Journal d'activité pour tracer les événements importants."""

    class Action(models.TextChoices):
        PROJECT_CREATED = "PROJECT_CREATED", "Projet créé"
        PROJECT_UPDATED = "PROJECT_UPDATED", "Projet modifié"
        TASK_CREATED = "TASK_CREATED", "Tâche créée"
        TASK_ASSIGNED = "TASK_ASSIGNED", "Tâche assignée"
        TASK_STATUS_CHANGED = "TASK_STATUS_CHANGED", "Statut de tâche modifié"
        COMMENT_ADDED = "COMMENT_ADDED", "Commentaire ajouté"
        ATTACHMENT_ADDED = "ATTACHMENT_ADDED", "Pièce jointe ajoutée"
        MEMBER_ADDED = "MEMBER_ADDED", "Membre ajouté"
        TEAM_CREATED = "TEAM_CREATED", "Équipe créée"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=50, choices=Action.choices)
    model_name = models.CharField(max_length=50)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    object_repr = models.CharField(max_length=200, blank=True)
    details = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Journal d'activité"
        verbose_name_plural = "Journaux d'activité"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["-timestamp"]),
            models.Index(fields=["user", "-timestamp"]),
            models.Index(fields=["action", "-timestamp"]),
        ]

    def __str__(self):
        return f"{self.action} - {self.object_repr} - {self.timestamp}"
