from django import forms
from django.contrib.auth import get_user_model
from .models import Team, TeamMembership

User = get_user_model()


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ["name", "description", "team_leader"]
        labels = {
            "name": "Nom",
            "description": "Description",
            "team_leader": "Chef d'équipe",
        }
        help_texts = {
            "team_leader": "Choisissez le leader de l'équipe. Par défaut : le créateur.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nom de l'équipe"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Description (optionnel)"}),
            "team_leader": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["team_leader"].queryset = User.objects.all().order_by(
            "last_name", "first_name", "email"
        )
        self.fields["team_leader"].empty_label = "— Créateur (moi) —"


class TeamMembershipForm(forms.ModelForm):
    class Meta:
        model = TeamMembership
        fields = ["user", "role"]
        labels = {
            "user": "Utilisateur",
            "role": "Rôle",
        }
        widgets = {
            "user": forms.Select(attrs={"class": "form-select"}),
            "role": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = User.objects.all().order_by(
            "last_name", "first_name", "email"
        )
