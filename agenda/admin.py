from django.contrib import admin
from .models import CalendarEvent


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ("title", "start_date", "event_type", "created_by")
    list_filter = ("event_type", "start_date")
    search_fields = ("title", "description")
