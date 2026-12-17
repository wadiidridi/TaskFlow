from django import forms
from .models import Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = [
            "title", "description", "project", "assigned_to",
            "start_date", "due_date", "priority", "status",
            "estimated_hours", "actual_hours",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Titre de la tâche"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Description..."}),
            "project": forms.Select(attrs={"class": "form-select"}),
            "assigned_to": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "estimated_hours": forms.NumberInput(attrs={"class": "form-control", "step": "0.5"}),
            "actual_hours": forms.NumberInput(attrs={"class": "form-control", "step": "0.5"}),
        }
