"""Vues de l'application dashboard.

Le tableau de bord réel (statistiques PostgreSQL + Chart.js) est géré par
`core:home`. Cette application sert de point d'entrée compatible :
`/dashboard/` redirige vers le tableau de bord principal.
"""

from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required


@login_required
def dashboard_view(request):
    """Redirige vers le tableau de bord principal."""
    return redirect("core:home")
