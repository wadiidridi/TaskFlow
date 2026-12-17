from django.contrib import admin
from .models import Project, ProjectMembership


class ProjectMembershipInline(admin.TabularInline):
    model = ProjectMembership
    extra = 1


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "project_manager", "team", "status", "priority", "deadline", "created_date")
    list_filter = ("status", "priority", "team", "created_date")
    search_fields = ("name", "description")
    inlines = [ProjectMembershipInline]
    ordering = ("-created_date",)


@admin.register(ProjectMembership)
class ProjectMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "project", "role", "joined_date")
    list_filter = ("role", "project")
    search_fields = ("user__email", "project__name")
