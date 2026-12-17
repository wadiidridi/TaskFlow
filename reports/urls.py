"""URLs de l'application reports."""

from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.reports_index, name="index"),
    path("projets/", views.projects_report, name="projects"),
    path("taches/", views.tasks_report, name="tasks"),
    path("export/excel/", views.export_excel, name="export_excel"),
    path("export/pdf/", views.export_pdf, name="export_pdf"),
]
