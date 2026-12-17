from django.db import models
from django.conf import settings
from tasks.models import Task


class Comment(models.Model):
    """Un commentaire sur une tâche."""

    task = models.ForeignKey(
        Task, on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    content = models.TextField()
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    is_edited = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Commentaire"
        verbose_name_plural = "Commentaires"
        ordering = ["-created_date"]
        indexes = [
            models.Index(fields=["task", "-created_date"]),
        ]

    def __str__(self):
        return f"Commentaire de {self.author.email} sur {self.task.title}"

    def save(self, *args, **kwargs):
        if self.pk:
            self.is_edited = True
        super().save(*args, **kwargs)
