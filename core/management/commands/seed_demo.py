"""Commande : python manage.py seed_demo

Remplit la base de démonstration TaskFlow avec des données réalistes :
10 utilisateurs, 3 équipes, 5 projets, 30 tâches, commentaires,
notifications et événements de calendrier.

Idempotente : relancer la commande ne crée aucun doublon.
Utilisez --wipe pour repartir de zéro (supprime d'abord les données démo).
"""

from datetime import datetime, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from teams.models import Team, TeamMembership
from projects.models import Project, ProjectMembership
from tasks.models import Task
from comments.models import Comment
from notifications.models import Notification
from agenda.models import CalendarEvent
from core.models import ActivityLog

DEFAULT_PASSWORD = "TaskFlow2026!"
ADMIN_PASSWORD = "AdminTaskFlow2026!"

# (email, username, prénom, nom, rôle)
USERS = [
    ("admin@taskflow.local", "admin", "Admin", "TaskFlow", "ADMIN"),
    ("pm.marie@taskflow.local", "marie.dupont", "Marie", "Dupont", "PM"),
    ("pm.thomas@taskflow.local", "thomas.bernard", "Thomas", "Bernard", "PM"),
    ("lucas.martin@taskflow.local", "lucas.martin", "Lucas", "Martin", "MEMBER"),
    ("julie.roux@taskflow.local", "julie.roux", "Julie", "Roux", "MEMBER"),
    ("karim.benali@taskflow.local", "karim.benali", "Karim", "Benali", "MEMBER"),
    ("sofia.rossi@taskflow.local", "sofia.rossi", "Sofia", "Rossi", "MEMBER"),
    ("pierre.moreau@taskflow.local", "pierre.moreau", "Pierre", "Moreau", "MEMBER"),
    ("amina.diallo@taskflow.local", "amina.diallo", "Amina", "Diallo", "MEMBER"),
    ("hugo.lambert@taskflow.local", "hugo.lambert", "Hugo", "Lambert", "MEMBER"),
]

# (nom, description, email du leader)
TEAMS = [
    ("Équipe Produit", "Développement et livraison des fonctionnalités produit.", "pm.marie@taskflow.local"),
    ("Équipe Design", "Design UI/UX, charte graphique et prototypes.", "pm.thomas@taskflow.local"),
    ("Équipe Data", "Analyse, reporting et infrastructures de données.", "amina.diallo@taskflow.local"),
]

# (nom, description, email PM, nom équipe, statut, priorité, offset début, offset fin)
PROJECTS = [
    ("Refonte du site web",
     "Refonte complète du site public : maquettes, intégration et optimisation SEO.",
     "pm.marie@taskflow.local", "Équipe Produit", "ACTIVE", "HIGH", -30, 45),
    ("Application mobile TaskFlow",
     "Application mobile iOS/Android synchronisée avec le Kanban web.",
     "pm.thomas@taskflow.local", "Équipe Produit", "ACTIVE", "CRITICAL", -15, 75),
    ("Migration vers le cloud",
     "Migration des serveurs vers une infrastructure cloud managée.",
     "pm.marie@taskflow.local", "Équipe Data", "PLANNING", "MEDIUM", 5, 120),
    ("Charte graphique 2026",
     "Actualisation de la charte graphique et du design system.",
     "pm.thomas@taskflow.local", "Équipe Design", "ON_HOLD", "LOW", -45, 30),
    ("Dashboard analytique",
     "Tableau de bord temps réel avec KPIs métier et exports automatiques.",
     "amina.diallo@taskflow.local", "Équipe Data", "ACTIVE", "HIGH", -20, 60),
]

# (titre projet, [titres de tâches])
PROJECT_TASKS = {
    "Refonte du site web": [
        "Audit SEO et analyse de la concurrence",
        "Maquettes desktop et mobile (Figma)",
        "Intégration de la page d'accueil",
        "Optimisation des temps de chargement",
        "Recette et test sur navigateurs",
        "Mise en production",
    ],
    "Application mobile TaskFlow": [
        "Cahier des charges mobile",
        "Prototype interactif des écrans clés",
        "Développement de l'authentification",
        "Synchronisation Kanban hors-ligne",
        "Tests utilisateurs sur iOS",
        "Publication sur les stores",
    ],
    "Migration vers le cloud": [
        "Inventaire des serveurs existants",
        "Choix de l'offre cloud et chiffrage",
        "Bascule de la base de données",
        "Plan de retour arrière",
        "Migration des fichiers médias",
        "Validation des performances",
    ],
    "Charte graphique 2026": [
        "Recherche d'inspirations",
        "Définition de la palette de couleurs",
        "Création du jeu d'icônes",
        "Mise à jour du design system",
        "Revue interne",
        "Diffusion de la charte",
    ],
    "Dashboard analytique": [
        "Modélisation des indicateurs",
        "Connexion aux sources de données",
        "Graphiques de suivi hebdomadaire",
        "Export automatique Excel/PDF",
        "Tests de performance",
        "Formation des utilisateurs",
    ],
}

# (titre projet, [(tâche, statut, priorité, assigné, offset échéance)])
TASK_STATUS_PLAN = [
    ("DONE", "MEDIUM", -20),
    ("DONE", "LOW", -12),
    ("IN_REVIEW", "HIGH", -3),
    ("IN_PROGRESS", "HIGH", 6),
    ("TODO", "MEDIUM", 18),
    ("TODO", "LOW", 32),
]

MEMBER_EMAILS = [
    "lucas.martin@taskflow.local",
    "julie.roux@taskflow.local",
    "karim.benali@taskflow.local",
    "sofia.rossi@taskflow.local",
    "pierre.moreau@taskflow.local",
    "hugo.lambert@taskflow.local",
    "amina.diallo@taskflow.local",
]


class Command(BaseCommand):
    help = "Remplit la base avec des données de démonstration (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--wipe",
            action="store_true",
            help="Supprime d'abord toutes les données de démonstration.",
        )

    def handle(self, *args, **options):
        if options["wipe"]:
            self.wipe()

        today = timezone.now().date()
        created = {"users": 0, "teams": 0, "projects": 0, "tasks": 0,
                   "comments": 0, "notifications": 0, "events": 0}

        # --- Utilisateurs ---
        users = {}
        for email, username, first, last, role in USERS:
            user, was_created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": username,
                    "first_name": first,
                    "last_name": last,
                    "role": role,
                },
            )
            if was_created:
                user.set_password(ADMIN_PASSWORD if role == "ADMIN" else DEFAULT_PASSWORD)
                if role == "ADMIN":
                    user.is_staff = True
                    user.is_superuser = True
                user.save()
                created["users"] += 1
            users[email] = user

        # --- Équipes ---
        teams = {}
        for name, description, leader_email in TEAMS:
            team, was_created = Team.objects.get_or_create(
                name=name,
                defaults={
                    "description": description,
                    "team_leader": users[leader_email],
                },
            )
            if was_created:
                created["teams"] += 1
            # Le leader + une rotation de membres
            for email in [leader_email] + MEMBER_EMAILS[:4]:
                TeamMembership.objects.get_or_create(
                    team=team, user=users[email],
                    defaults={
                        "role": "LEADER" if email == leader_email else "MEMBER"
                    },
                )
            teams[name] = team

        # --- Projets ---
        projects = {}
        for name, desc, pm_email, team_name, status, priority, start_off, end_off in PROJECTS:
            project, was_created = Project.objects.get_or_create(
                name=name,
                defaults={
                    "description": desc,
                    "project_manager": users[pm_email],
                    "team": teams[team_name],
                    "status": status,
                    "priority": priority,
                    "start_date": today + timedelta(days=start_off),
                    "deadline": today + timedelta(days=end_off),
                },
            )
            if was_created:
                created["projects"] += 1
            projects[name] = project

            # Membres du projet : PM + 4 membres
            members = [users[pm_email]] + [users[e] for e in MEMBER_EMAILS[:4]]
            for member in members:
                ProjectMembership.objects.get_or_create(
                    project=project, user=member,
                    defaults={"role": "MANAGER" if member.email == pm_email else "MEMBER"},
                )

        # --- Tâches (6 par projet = 30) ---
        for project_name, titles in PROJECT_TASKS.items():
            project = projects[project_name]
            pm = project.project_manager
            team_members = list(project.memberships.all())[:5]
            for index, title in enumerate(titles):
                status, priority, due_off = TASK_STATUS_PLAN[index]
                assignee = pm if index < 2 else team_members[index % len(team_members)].user
                task, was_created = Task.objects.get_or_create(
                    project=project,
                    title=title,
                    defaults={
                        "description": (
                            f"Étape {index + 1} du projet « {project_name} ». "
                            "Livrable attendu, validé par le chef de projet."
                        ),
                        "status": status,
                        "priority": priority,
                        "assigned_to": assignee,
                        "created_by": pm,
                        "start_date": today + timedelta(days=-25 + index * 7),
                        "due_date": today + timedelta(days=due_off),
                        "estimated_hours": 4 + index * 2,
                        "actual_hours": 6 if status == "DONE" else 0,
                    },
                )
                if was_created:
                    created["tasks"] += 1

        # --- Commentaires ---
        sample_task = Task.objects.filter(status="IN_PROGRESS").first()
        if sample_task:
            comment, was_created = Comment.objects.get_or_create(
                task=sample_task,
                content="Avancement conforme au planning, bien joué !",
                defaults={"author": users["pm.marie@taskflow.local"]},
            )
            if was_created:
                created["comments"] += 1
            comment2, was_created = Comment.objects.get_or_create(
                task=sample_task,
                content="Merci, je finalise la revue demain matin.",
                defaults={"author": sample_task.assigned_to or users["lucas.martin@taskflow.local"]},
            )
            if was_created:
                created["comments"] += 1

        # --- Notifications ---
        notif_specs = [
            ("lucas.martin@taskflow.local", "Nouvelle tâche assignée",
             "Marie Dupont vous a assigné une tâche sur « Refonte du site web ».",
             "TASK_ASSIGNED"),
            ("julie.roux@taskflow.local", "Échéance proche",
             "Une de vos tâches arrive à échéance dans moins d'une semaine.",
             "TASK_DEADLINE"),
            ("amina.diallo@taskflow.local", "Ajoutée à un projet",
             "Vous avez été ajoutée au projet « Dashboard analytique ».",
             "PROJECT_MEMBER"),
        ]
        for email, title, message, ntype in notif_specs:
            notif, was_created = Notification.objects.get_or_create(
                user=users[email], title=title, message=message, type=ntype
            )
            if was_created:
                created["notifications"] += 1

        # --- Événements de calendrier ---
        event_specs = [
            ("Revue de sprint", today + timedelta(days=3), 10),
            ("Démo client", today + timedelta(days=12), 14),
            ("Livraison du sprint", today + timedelta(days=21), 16),
        ]
        for title, day, hour in event_specs:
            start = timezone.make_aware(
                datetime.combine(day, datetime.min.time()).replace(hour=hour)
            )
            event, was_created = CalendarEvent.objects.get_or_create(
                title=title, start_date=start,
                defaults={
                    "description": "Événement planifié par l'équipe.",
                    "created_by": users["pm.marie@taskflow.local"],
                    "event_type": "meeting",
                },
            )
            if was_created:
                created["events"] += 1

        # --- Journal d'activité ---
        ActivityLog.objects.get_or_create(
            user=users["admin@taskflow.local"],
            action=ActivityLog.Action.PROJECT_CREATED,
            model_name="Seed",
            object_repr="seed_demo",
            defaults={"details": "Données de démonstration générées"},
        )

        self.stdout.write(self.style.SUCCESS("\n=== seed_demo terminé ==="))
        for label, value in created.items():
            self.stdout.write(f"  {label}: {value} créé(s)")
        if all(v == 0 for v in created.values()):
            self.stdout.write(
                self.style.WARNING(
                    "  Rien à créer : les données de démonstration existent déjà."
                )
            )
        self.stdout.write(
            f"  Connexion démo : pm.marie@taskflow.local / {DEFAULT_PASSWORD}"
        )

    def wipe(self):
        """Supprime les données de démonstration (utilisateurs de démo inclus)."""
        emails = [email for email, *_ in USERS if email != "admin@taskflow.local"]
        Notification.objects.filter(user__email__in=emails).delete()
        CalendarEvent.objects.filter(created_by__email__in=emails).delete()
        Comment.objects.filter(author__email__in=emails).delete()
        Task.objects.filter(created_by__email__in=emails).delete()
        Project.objects.all().delete()
        Team.objects.all().delete()
        User.objects.filter(email__in=emails).delete()
        self.stdout.write(self.style.WARNING("Données de démonstration supprimées."))
