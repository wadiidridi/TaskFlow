"""Formulaires de l'administration TaskFlow (gestion des utilisateurs)."""

from django import forms

from accounts.models import User


class AdminUserForm(forms.ModelForm):
    """Création / modification d'un utilisateur depuis le back-office.

    - Mot de passe requis à la création, facultatif à la modification
      (vide = on conserve l'ancien).
    - Le statut d'administration (is_staff / is_superuser) suit le rôle,
      exactement comme l'inscription et le seed : un Administrator peut
      accéder à /admin/, les autres non.
    """

    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(render_value=False),
        required=False,
        help_text="Requis à la création. Laisser vide pour conserver le mot de passe actuel.",
    )

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "role", "is_active"]
        labels = {
            "username": "Nom d'utilisateur",
            "email": "Email",
            "first_name": "Prénom",
            "last_name": "Nom",
            "role": "Rôle",
            "is_active": "Compte actif",
        }
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].widget.attrs.update({"class": "form-control"})
        self.fields["username"].required = True
        self.fields["email"].required = True

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk is None and not cleaned.get("password"):
            self.add_error("password", "Ce champ est requis à la création.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        # Cohérence staff / rôle (idem inscription et seed_demo)
        is_admin = user.role == User.Role.ADMINISTRATOR
        user.is_staff = is_admin
        user.is_superuser = is_admin
        if commit:
            user.save()
        return user
