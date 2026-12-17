from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "type", "is_read", "created_date")
    list_filter = ("type", "is_read", "created_date")
    search_fields = ("title", "message", "user__email")
    ordering = ("-created_date",)
    actions = ["mark_as_read"]

    @admin.action(description="Marquer comme lues")
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
