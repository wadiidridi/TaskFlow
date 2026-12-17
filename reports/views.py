"""Vues de l'application reports : statistiques et exports Excel/PDF."""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Count, Q

from tasks.models import Task
from projects.models import Project

from .utils import get_scope


@login_required
def reports_index(request):
    """Page des rapports avec statistiques réelles."""
    projects, tasks = get_scope(request.user)

    tasks_by_status = {
        s.value: tasks.filter(status=s.value).count() for s in Task.Status
    }
    tasks_by_priority = {
        p.value: tasks.filter(priority=p.value).count() for p in Task.Priority
    }
    projects_by_status = {
        s.value: projects.filter(status=s.value).count() for s in Project.Status
    }

    total_tasks = tasks.count()
    done_tasks = tasks_by_status.get("DONE", 0)
    completion_rate = round(done_tasks * 100 / total_tasks) if total_tasks else 0

    total_hours = sum(t.estimated_hours or 0 for t in tasks)
    actual_hours = sum(t.actual_hours or 0 for t in tasks)

    context = {
        "total_projects": projects.count(),
        "total_tasks": total_tasks,
        "done_tasks": done_tasks,
        "completion_rate": completion_rate,
        "overdue_tasks": tasks.filter(due_date__lt=timezone.now().date())
        .exclude(status="DONE")
        .count(),
        "total_hours": float(total_hours),
        "actual_hours": float(actual_hours),
        "tasks_by_status": tasks_by_status,
        "tasks_by_priority": tasks_by_priority,
        "projects_by_status": projects_by_status,
        "chart_tasks_status": list(tasks_by_status.values()),
        "chart_projects_status": list(projects_by_status.values()),
    }
    return render(request, "reports/index.html", context)


@login_required
def projects_report(request):
    """Rapport de progression détaillé des projets."""
    projects, tasks = get_scope(request.user)
    rows = []
    for project in projects.select_related("project_manager"):
        p_tasks = tasks.filter(project=project)
        rows.append({
            "project": project,
            "total_tasks": p_tasks.count(),
            "done_tasks": p_tasks.filter(status="DONE").count(),
        })
    rows.sort(key=lambda r: -r["project"].progress)
    return render(request, "reports/projects.html", {"rows": rows})


@login_required
def tasks_report(request):
    """Rapport détaillé des tâches (statuts, priorités, heures)."""
    projects, tasks = get_scope(request.user)
    tasks_by_status = {s.value: tasks.filter(status=s.value).count() for s in Task.Status}
    tasks_by_priority = {p.value: tasks.filter(priority=p.value).count() for p in Task.Priority}

    overdue = tasks.filter(due_date__lt=timezone.now().date()).exclude(status="DONE")
    total_est = sum(t.estimated_hours or 0 for t in tasks)
    total_act = sum(t.actual_hours or 0 for t in tasks)

    ordered = tasks.select_related("project", "assigned_to").order_by("due_date")
    return render(request, "reports/tasks.html", {
        "tasks": ordered[:100],
        "tasks_by_status": tasks_by_status,
        "tasks_by_priority": tasks_by_priority,
        "overdue_count": overdue.count(),
        "total_tasks": tasks.count(),
        "total_est": float(total_est),
        "total_act": float(total_act),
        "chart_status": list(tasks_by_status.values()),
    })


@login_required
def export_excel(request):
    """Export Excel (openpyxl) : feuilles Projets et Tâches."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    projects, tasks = get_scope(request.user)

    wb = Workbook()
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill("solid", fgColor="1E293B")
    center = Alignment(horizontal="center", vertical="center")
    thin = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    def style_header(ws, ncols):
        for col in range(1, ncols + 1):
            cell = ws.cell(row=1, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center
            cell.border = thin

    # --- Feuille Projets ---
    ws1 = wb.active
    ws1.title = "Projets"
    ws1.append(["Projet", "Statut", "Priorité", "Chef de projet", "Début",
                "Échéance", "Progression", "Tâches", "Terminées"])
    for project in projects.select_related("project_manager"):
        p_tasks = tasks.filter(project=project)
        ws1.append([
            project.name,
            project.get_status_display(),
            project.get_priority_display(),
            project.project_manager.get_full_name() or project.project_manager.email,
            project.start_date or "-",
            project.deadline or "-",
            f"{project.progress}%",
            p_tasks.count(),
            p_tasks.filter(status="DONE").count(),
        ])
    style_header(ws1, 9)
    widths = [28, 14, 12, 24, 12, 12, 12, 9, 11]
    for i, w in enumerate(widths, 1):
        ws1.column_dimensions[chr(64 + i)].width = w

    # --- Feuille Tâches ---
    ws2 = wb.create_sheet("Taches")
    ws2.append(["Tâche", "Projet", "Statut", "Priorité", "Assigné à",
                "Échéance", "Heures estimées", "Heures réelles"])
    for task in tasks.select_related("project", "assigned_to"):
        ws2.append([
            task.title,
            task.project.name,
            task.get_status_display(),
            task.get_priority_display(),
            task.assigned_to.get_full_name() if task.assigned_to else "Non assigné",
            task.due_date or "-",
            float(task.estimated_hours or 0),
            float(task.actual_hours or 0),
        ])
    style_header(ws2, 8)
    for i, w in enumerate([34, 26, 14, 12, 24, 12, 16, 14], 1):
        ws2.column_dimensions[chr(64 + i)].width = w

    # --- Feuille Résumé ---
    ws3 = wb.create_sheet("Resume")
    ws3.append(["Indicateur", "Valeur"])
    ws3.append(["Projets", projects.count()])
    ws3.append(["Tâches", tasks.count()])
    ws3.append(["Tâches terminées", tasks.filter(status="DONE").count()])
    ws3.append(["Tâches en retard", tasks.filter(due_date__lt=timezone.now().date()).exclude(status="DONE").count()])
    ws3.append(["Généré le", timezone.now().strftime("%d/%m/%Y %H:%M")])
    style_header(ws3, 2)
    ws3.column_dimensions["A"].width = 26
    ws3.column_dimensions["B"].width = 22

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="taskflow_rapport_{timezone.now():%Y-%m-%d}.xlsx"'
    )
    wb.save(response)
    return response


@login_required
def export_pdf(request):
    """Export PDF (reportlab) : synthèse des projets et tâches."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    )

    projects, tasks = get_scope(request.user)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="taskflow_rapport_{timezone.now():%Y-%m-%d}.pdf"'
    )

    doc = SimpleDocTemplate(response, pagesize=A4,
                            leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleFR", parent=styles["Title"],
                                 textColor=colors.HexColor("#1E293B"), fontSize=18)
    subtitle = ParagraphStyle("Sub", parent=styles["Normal"],
                              textColor=colors.HexColor("#64748B"), fontSize=10)
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8.5)

    story = [
        Paragraph("TaskFlow — Rapport d'activité", title_style),
        Paragraph(f"Généré le {timezone.now().strftime('%d/%m/%Y à %H:%M')} "
                  f"par {request.user.get_full_name() or request.user.email}", subtitle),
        Spacer(1, 0.5 * cm),
    ]

    # KPIs
    total_tasks = tasks.count()
    done = tasks.filter(status="DONE").count()
    kpi_data = [
        ["Indicateur", "Valeur"],
        ["Projets", str(projects.count())],
        ["Tâches totales", str(total_tasks)],
        ["Tâches terminées", str(done)],
        ["Taux de complétion", f"{round(done * 100 / total_tasks) if total_tasks else 0} %"],
        ["Tâches en retard", str(tasks.filter(due_date__lt=timezone.now().date()).exclude(status="DONE").count())],
    ]
    kpi_table = Table(kpi_data, colWidths=[7 * cm, 5 * cm])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [kpi_table, Spacer(1, 0.7 * cm)]

    # Projets
    story.append(Paragraph("Progression des projets", styles["Heading2"]))
    proj_data = [["Projet", "Statut", "Progression", "Tâches", "Terminées"]]
    for project in projects.select_related("project_manager")[:20]:
        p_tasks = tasks.filter(project=project)
        proj_data.append([
            Paragraph(project.name, cell_style),
            project.get_status_display(),
            f"{project.progress} %",
            str(p_tasks.count()),
            str(p_tasks.filter(status="DONE").count()),
        ])
    if len(proj_data) == 1:
        proj_data.append(["Aucun projet", "-", "-", "-", "-"])
    proj_table = Table(proj_data, colWidths=[6.2 * cm, 3.2 * cm, 2.6 * cm, 1.8 * cm, 2.2 * cm])
    proj_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [proj_table, Spacer(1, 0.7 * cm)]

    # Tâches en retard
    story.append(Paragraph("Tâches en retard", styles["Heading2"]))
    late = tasks.filter(due_date__lt=timezone.now().date()).exclude(status="DONE")[:15]
    late_data = [["Tâche", "Projet", "Échéance", "Priorité"]]
    for task in late:
        late_data.append([
            Paragraph(task.title, cell_style),
            Paragraph(task.project.name, cell_style),
            task.due_date.strftime("%d/%m/%Y"),
            task.get_priority_display(),
        ])
    if len(late_data) == 1:
        late_data.append(["Aucune tâche en retard 🎉", "-", "-", "-"])
    late_table = Table(late_data, colWidths=[7 * cm, 5 * cm, 3 * cm, 2.5 * cm])
    late_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DC2626")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FEF2F2")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(late_table)

    doc.build(story)
    return response
