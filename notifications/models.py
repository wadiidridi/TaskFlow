from django.db import models
from django.conf import settings


class Notification(models.Model):
    """Une notification interne pour un utilisateur."""

    class Type(models.TextChoices):
        TASK_ASSIGNED = "TASK_ASSIGNED", "Nouvelle tâche assignée"
        TASK_DEADLINE = "TASK_DEADLINE", "Échéance proche"
        TASK_STATUS = "TASK_STATUS", "Changement de statut"
        NEW_COMMENT = "NEW_COMMENT", "Nouveau commentaire"
        PROJECT_MEMBER = "PROJECT_MEMBER", "Ajouté à un projet"
        TEAM_MEMBER = "TEAM_MEMBER", "Ajouté à une équipe"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    type = models.CharField(max_length=30, choices=Type.choices)
    is_read = models.BooleanField(default=False)
    created_date = models.DateTimeField(auto_now_add=True)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ["-created_date"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["-created_date"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.user.email}"

    def mark_as_read(self):
        self.is_read = True
        self.save(update_fields=["is_read"])
