from django.contrib import admin
from .models import Task, Attachment


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "assigned_to", "status", "priority", "due_date", "created_date")
    list_filter = ("status", "priority", "project", "created_date")
    search_fields = ("title", "description")
    inlines = [AttachmentInline]
    ordering = ("-created_date",)
    date_hierarchy = "created_date"


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ("filename", "task", "uploaded_by", "uploaded_date", "size_display")
    list_filter = ("uploaded_date",)
    search_fields = ("filename", "task__title")
