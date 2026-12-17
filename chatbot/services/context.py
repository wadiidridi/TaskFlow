"""Construction du contexte de données envoyé au modèle IA.

Toutes les statistiques sont calculées ici, avec Django ORM, sur le
périmètre exactement autorisé à l'utilisateur (même fonction de permissions
que les rapports : ``reports.utils.get_scope``).

Le modèle IA ne reçoit QUE ce contexte vérifié : il ne calcule rien et
n'invente aucun enregistrement.
"""

from datetime import timedelta

from django.utils import timezone

from reports.utils import get_scope

# Libellés français (les choix des modèles sont en anglais)
PROJECT_STATUS_FR = {
    "PLANNING": "Planification",
    "ACTIVE": "Actif",
    "ON_HOLD": "En pause",
    "COMPLETED": "Terminé",
    "CANCELLED": "Annulé",
}
TASK_STATUS_FR = {
    "TODO": "À faire",
    "IN_PROGRESS": "En cours",
    "IN_REVIEW": "En révision",
    "DONE": "Terminé",
}
PRIORITY_FR = {
    "LOW": "Basse",
    "MEDIUM": "Moyenne",
    "HIGH": "Haute",
    "CRITICAL": "Critique",
}
FINISHED_PROJECT_STATUSES = ("COMPLETED", "CANCELLED")

# Fenêtres de temps
NEAR_DEADLINE_DAYS = 7     # échéance projet/prochaine dans 7 jours
URGENT_TASK_DAYS = 3       # tâche urgente si échéance dans 3 jours
MAX_ITEMS = 15             # taille maximale des listes envoyées au modèle


def _fmt_date(value):
    """Format JJ/MM/AAAA, ou 'non définie'."""
    return value.strftime("%d/%m/%Y") if value else "non définie"


def _days_left(deadline, today):
    """Nombre de jours restants (négatif = retard)."""
    if not deadline:
        return None
    return (deadline - today).days


def build_context(user):
    """Construit le dictionnaire de données réelles pour l'utilisateur.

    Retourne un dict JSON-serialisable limité au périmètre autorisé.
    """
    today = timezone.now().date()
    projects, tasks = get_scope(user)

    # --- Projets ---
    active_projects = projects.filter(status="ACTIVE").count()
    delayed_projects = [
        p for p in projects.select_related("project_manager")
        if p.deadline and p.is_overdue
    ]
    delayed_projects.sort(key=lambda p: p.deadline)

    upcoming_projects = [
        p for p in projects.select_related("project_manager")
        if p.deadline
        and not p.is_overdue
        and p.status not in FINISHED_PROJECT_STATUSES
        and 0 <= _days_left(p.deadline, today) <= NEAR_DEADLINE_DAYS
    ]
    upcoming_projects.sort(key=lambda p: p.deadline)

    project_summaries = []
    for project in projects.select_related("project_manager")[:MAX_ITEMS]:
        p_tasks = tasks.filter(project=project)
        total = p_tasks.count()
        done = p_tasks.filter(status="DONE").count()
        overdue_count = p_tasks.filter(due_date__lt=today).exclude(
            status="DONE"
        ).count()
        project_summaries.append({
            "name": project.name,
            "status": PROJECT_STATUS_FR.get(project.status, project.status),
            "priority": PRIORITY_FR.get(project.priority, project.priority),
            "deadline": _fmt_date(project.deadline),
            "days_left": _days_left(project.deadline, today),
            "is_overdue": project.is_overdue,
            "progress_percent": project.progress,
            "manager": (
                project.project_manager.get_full_name()
                or project.project_manager.email
                if project.project_manager else "non défini"
            ),
            "tasks_total": total,
            "tasks_done": done,
            "tasks_overdue": overdue_count,
        })

    # --- Tâches ---
    tasks_by_status = {
        TASK_STATUS_FR.get(status, status): tasks.filter(status=status).count()
        for status, _ in [
            ("TODO", ""), ("IN_PROGRESS", ""), ("IN_REVIEW", ""), ("DONE", "")
        ]
    }
    overdue_qs = tasks.filter(due_date__lt=today).exclude(status="DONE")
    overdue_count = overdue_qs.count()

    # Tâches urgentes : en retard, critique, haute priorité ou échéance proche
    urgent = tasks.filter(status__in=["TODO", "IN_PROGRESS", "IN_REVIEW"]).filter(
        urgent_task_q(today)
    )
    urgent_items = []
    for task in urgent.select_related("project", "assigned_to")[:MAX_ITEMS]:
        urgent_items.append(_task_row(task, today))

    my_tasks_qs = tasks.filter(assigned_to=user).exclude(status="DONE")
    my_items = [
        _task_row(t, today)
        for t in my_tasks_qs.select_related("project", "assigned_to")
        .order_by("due_date")[:MAX_ITEMS]
    ]

    # --- Échéances à venir (7 jours) ---
    deadlines = []
    for task in (
        tasks.filter(status__in=["TODO", "IN_PROGRESS", "IN_REVIEW"])
        .filter(due_date__gte=today, due_date__lte=today + timedelta(days=NEAR_DEADLINE_DAYS))
        .select_related("project", "assigned_to")
        .order_by("due_date")[:MAX_ITEMS]
    ):
        deadlines.append({
            "type": "tâche",
            "title": task.title,
            "project": task.project.name,
            "date": _fmt_date(task.due_date),
            "days_left": _days_left(task.due_date, today),
        })
    for project in upcoming_projects[:MAX_ITEMS]:
        deadlines.append({
            "type": "projet",
            "title": project.name,
            "project": project.name,
            "date": _fmt_date(project.deadline),
            "days_left": _days_left(project.deadline, today),
        })
    deadlines.sort(key=lambda d: d["days_left"] if d["days_left"] is not None else 0)

    # --- Charge de travail par membre (dans les projets visibles) ---
    workload = _build_workload(projects, tasks, today)

    return {
        "date_du_jour": today.strftime("%d/%m/%Y"),
        "utilisateur": {
            "nom": user.get_full_name() or user.email,
            "role": user.get_role_display() if hasattr(user, "get_role_display") else "",
        },
        "projets": {
            "total": projects.count(),
            "actifs": active_projects,
            "en_retard": len(delayed_projects),
            "par_statut": {
                PROJECT_STATUS_FR.get(status, status): projects.filter(
                    status=status
                ).count()
                for status, _ in [
                    ("PLANNING", ""), ("ACTIVE", ""), ("ON_HOLD", ""),
                    ("COMPLETED", ""), ("CANCELLED", ""),
                ]
            },
            "en_retard_detail": [
                _project_row(p, today) for p in delayed_projects[:MAX_ITEMS]
            ],
            "proches_echeance": [
                _project_row(p, today) for p in upcoming_projects[:MAX_ITEMS]
            ],
            "resume": project_summaries,
        },
        "taches": {
            "total": tasks.count(),
            "en_retard": overdue_count,
            "par_statut": tasks_by_status,
            "urgent": urgent_items,
            "assignees_moi": my_items,
        },
        "echeances_7_jours": deadlines,
        "charge_par_membre": workload,
    }


def _task_row(task, today):
    """Ligne compacte pour une tâche."""
    return {
        "title": task.title,
        "project": task.project.name,
        "status": TASK_STATUS_FR.get(task.status, task.status),
        "priority": PRIORITY_FR.get(task.priority, task.priority),
        "due_date": _fmt_date(task.due_date),
        "days_left": _days_left(task.due_date, today),
        "is_overdue": task.is_overdue,
        "assigned_to": (
            task.assigned_to.get_full_name() or task.assigned_to.email
            if task.assigned_to else "non assignée"
        ),
    }


def _project_row(project, today):
    return {
        "name": project.name,
        "status": PROJECT_STATUS_FR.get(project.status, project.status),
        "deadline": _fmt_date(project.deadline),
        "days_left": _days_left(project.deadline, today),
        "progress_percent": project.progress,
        "manager": (
            project.project_manager.get_full_name()
            or project.project_manager.email
            if project.project_manager else "non défini"
        ),
    }


def urgent_task_q(today):
    """Q : tâche urgente = échue, échéance ≤ URGENT_TASK_DAYS, ou priorité haute/critique."""
    from django.db.models import Q

    return (
        Q(due_date__lt=today)
        | Q(due_date__lte=today + timedelta(days=URGENT_TASK_DAYS))
        | Q(priority="CRITICAL")
        | Q(priority="HIGH")
    )


def _build_workload(projects, tasks, today):
    """Nombre de tâches assignées / terminées / en retard par membre.

    Limite aux membres des projets visibles par l'utilisateur.
    """
    from accounts.models import User

    member_ids = set(
        projects.values_list("memberships__user_id", flat=True)
    ) | set(projects.values_list("project_manager_id", flat=True))
    member_ids.discard(None)
    if not member_ids:
        return []

    rows = []
    for user in User.objects.filter(id__in=member_ids, is_active=True):
        assigned = tasks.filter(assigned_to=user)
        total = assigned.count()
        if total == 0:
            continue
        rows.append({
            "name": user.get_full_name() or user.email,
            "assigned_tasks": total,
            "done_tasks": assigned.filter(status="DONE").count(),
            "overdue_tasks": assigned.filter(due_date__lt=today)
            .exclude(status="DONE")
            .count(),
            "in_progress_tasks": assigned.filter(status="IN_PROGRESS").count(),
        })

    rows.sort(key=lambda r: -r["assigned_tasks"])
    return rows[:MAX_ITEMS]


def render_context(context):
    """Sérialise le contexte en texte compact et lisible pour le modèle."""
    p = context["projets"]
    t = context["taches"]
    lines = [
        f"DATE DU JOUR : {context['date_du_jour']}",
        f"UTILISATEUR : {context['utilisateur']['nom']} ({context['utilisateur']['role']})",
        "",
        "== PROJETS ==",
        f"Total : {p['total']} | Actifs : {p['actifs']} | En retard : {p['en_retard']}",
        "Par statut : "
        + ", ".join(f"{k}={v}" for k, v in p["par_statut"].items()),
    ]

    if p["en_retard_detail"]:
        lines.append("Projets en retard :")
        for row in p["en_retard_detail"]:
            lines.append(
                f"  - {row['name']} | statut {row['status']} | échéance "
                f"{row['deadline']} ({row['days_left']} j) | avancement "
                f"{row['progress_percent']}% | chef {row['manager']}"
            )
    else:
        lines.append("Projets en retard : aucun")

    if p["proches_echeance"]:
        lines.append("Projets avec échéance dans les 7 jours :")
        for row in p["proches_echeance"]:
            lines.append(
                f"  - {row['name']} | {row['deadline']} ({row['days_left']} j) | "
                f"avancement {row['progress_percent']}%"
            )

    if p["resume"]:
        lines.append("Détail des projets :")
        for row in p["resume"]:
            lines.append(
                f"  - {row['name']} | {row['status']} | échéance {row['deadline']} | "
                f"avancement {row['progress_percent']}% | tâches "
                f"{row['tasks_done']}/{row['tasks_total']} terminées | "
                f"{row['tasks_overdue']} en retard | chef {row['manager']}"
            )

    lines += [
        "",
        "== TÂCHES ==",
        f"Total : {t['total']} | En retard : {t['en_retard']}",
        "Par statut : "
        + ", ".join(f"{k}={v}" for k, v in t["par_statut"].items()),
    ]

    if t["urgent"]:
        lines.append("Tâches urgentes (en retard, priorité haute/critique ou échéance ≤ 3 jours) :")
        for row in t["urgent"]:
            lines.append(_format_task(row))
    else:
        lines.append("Tâches urgentes : aucune")

    if t["assignees_moi"]:
        lines.append("Tâches assignées à l'utilisateur (non terminées) :")
        for row in t["assignees_moi"]:
            lines.append(_format_task(row))

    if context["echeances_7_jours"]:
        lines.append("")
        lines.append("ÉCHÉANCES DANS LES 7 JOURS :")
        for row in context["echeances_7_jours"]:
            lines.append(
                f"  - [{row['type']}] {row['title']} ({row['project']}) : "
                f"{row['date']} dans {row['days_left']} j"
            )

    if context["charge_par_membre"]:
        lines.append("")
        lines.append("CHARGE PAR MEMBRE :")
        for row in context["charge_par_membre"]:
            lines.append(
                f"  - {row['name']} : {row['assigned_tasks']} tâches assignées, "
                f"{row['done_tasks']} terminées, {row['overdue_tasks']} en retard, "
                f"{row['in_progress_tasks']} en cours"
            )

    return "\n".join(lines)


def _format_task(row):
    overdue = " [EN RETARD]" if row["is_overdue"] else ""
    return (
        f"  - {row['title']} | projet {row['project']} | {row['status']} | "
        f"priorité {row['priority']} | échéance {row['due_date']} | "
        f"assignée à {row['assigned_to']}{overdue}"
    )
