"""Formulaires de l'application agenda."""

from django import forms

from .models import CalendarEvent


class CalendarEventForm(forms.ModelForm):
    """Formulaire de création d'un événement de calendrier."""

    class Meta:
        model = CalendarEvent
        fields = ("title", "description", "start_date", "end_date")
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Titre de l'événement", "required": True}
            ),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 2, "placeholder": "Description (optionnel)"}
            ),
            "start_date": forms.DateTimeInput(
                attrs={"class": "form-control", "type": "datetime-local"}
            ),
            "end_date": forms.DateTimeInput(
                attrs={"class": "form-control", "type": "datetime-local"}
            ),
        }
