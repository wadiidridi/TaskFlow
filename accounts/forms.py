"""Formulaires de l'application accounts."""

from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.core.validators import FileExtensionValidator

from .models import User


class CustomUserCreationForm(UserCreationForm):
    """Formulaire d'inscription utilisateur."""

    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    role = forms.ChoiceField(choices=User.Role.choices, required=True)
    profile_picture = forms.ImageField(
        required=False,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png"])],
    )

    class Meta:
        model = User
        fields = (
            "username", "email", "first_name", "last_name",
            "role", "profile_picture", "password1", "password2",
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.role = self.cleaned_data["role"]
        # Un administrateur inscrit depuis zéro doit pouvoir accéder à
        # l'administration Django (/admin/), sinon le menu est un lien mort.
        if user.role == User.Role.ADMINISTRATOR:
            user.is_staff = True
            user.is_superuser = True
        if commit:
            user.save()
        return user


class CustomUserChangeForm(UserChangeForm):
    """Formulaire de modification du profil."""

    password = None  # On ne gère pas le mot de passe ici

    class Meta:
        model = User
        fields = (
            "username", "email", "first_name", "last_name",
            "role", "profile_picture", "bio",
        )

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Cet email est déjà utilisé par un autre utilisateur.")
        return email
