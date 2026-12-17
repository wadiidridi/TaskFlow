from django.contrib import admin
from .models import Team, TeamMembership


class TeamMembershipInline(admin.TabularInline):
    model = TeamMembership
    extra = 1


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "team_leader", "created_date", "updated_date")
    list_filter = ("created_date",)
    search_fields = ("name", "description")
    inlines = [TeamMembershipInline]
    ordering = ("name",)


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "team", "role", "joined_date")
    list_filter = ("role", "team")
    search_fields = ("user__email", "team__name")
