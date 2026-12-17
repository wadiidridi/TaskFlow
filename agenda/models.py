from django.db import models
from django.conf import settings


class CalendarEvent(models.Model):
    """Événement de calendrier (tâche ou échéance de projet)."""

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField(null=True, blank=True)
    event_type = models.CharField(max_length=20, default="task")
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="calendar_events",
    )
    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Événement calendrier"
        verbose_name_plural = "Événements calendrier"
        ordering = ["start_date"]

    def __str__(self):
        return self.title
