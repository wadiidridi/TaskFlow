"""Dump exact des donnees pour le scenario (jetable)."""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from teams.models import Team  # noqa: E402
from projects.models import Project  # noqa: E402
from tasks.models import Task  # noqa: E402

U = get_user_model()

print("=== UTILISATEURS ===")
for u in U.objects.all().order_by("role", "email"):
    print(f"  {u.role:8} | {u.email} | {u.get_full_name()}")

print("\n=== EQUIPES ===")
for t in Team.objects.all():
    leader = t.team_leader.get_full_name() if t.team_leader else "-"
    print(f"  {t.name} | leader: {leader} | membres: {t.memberships.count()}")

print("\n=== PROJETS ===")
for p in Project.objects.all().order_by("id"):
    pm = p.project_manager.get_full_name() if p.project_manager else "-"
    total = p.tasks.count()
    done = p.tasks.filter(status="DONE").count()
    print(f"  [{p.id}] {p.name} | statut={p.status} | prio={p.priority} "
          f"| echeance={p.deadline} | PM={pm} | taches={done}/{total} "
          f"| avancement={p.progress}% | membres={p.memberships.count()}")

print("\n=== TACHES (par statut) ===")
from django.db.models import Count  # noqa: E402
for row in Task.objects.values("status").annotate(c=Count("id")).order_by("status"):
    print(f"  {row['status']}: {row['c']}")

print("\n=== TACHES EN RETARD (toutes, non terminees) ===")
from django.utils import timezone  # noqa: E402
today = timezone.now().date()
overdue = Task.objects.filter(due_date__lt=today).exclude(status="DONE").order_by("due_date")
for t in overdue:
    print(f"  {t.title} | projet={t.project.name} | echeance={t.due_date} "
          f"| statut={t.status} | assignee={t.assigned_to.get_full_name() if t.assigned_to else '-'}")

print("\n=== PORTÉE pm.marie ===")
from reports.utils import get_scope  # noqa: E402
marie = U.objects.get(email="pm.marie@taskflow.local")
pj, tk = get_scope(marie)
print(f"  projets visibles: {pj.count()} -> {[p.name for p in pj]}")
print(f"  taches visibles: {tk.count()}")
print(f"  taches en retard visibles: {tk.filter(due_date__lt=today).exclude(status='DONE').count()}")

print("\n=== PORTÉE lucas.martin ===")
lucas = U.objects.get(email="lucas.martin@taskflow.local")
pj2, tk2 = get_scope(lucas)
print(f"  projets visibles: {pj2.count()} -> {[p.name for p in pj2]}")
print(f"  taches visibles: {tk2.count()}")
print(f"  taches en retard visibles: {tk2.filter(due_date__lt=today).exclude(status='DONE').count()}")

print("\n=== CHARGE (taches assignees par membre, portee admin) ===")
from accounts.models import User  # noqa: E402
rows = []
for u in User.objects.filter(is_active=True):
    c = Task.objects.filter(assigned_to=u).count()
    if c:
        rows.append((c, u.get_full_name()))
rows.sort(reverse=True)
for c, n in rows:
    print(f"  {n}: {c}")
