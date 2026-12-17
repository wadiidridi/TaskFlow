from django.contrib import admin
from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("user", "action", "model_name", "object_repr", "timestamp")
    list_filter = ("action", "timestamp")
    search_fields = ("object_repr", "details", "user__email")
    ordering = ("-timestamp",)
    readonly_fields = ("timestamp",)
