from django.contrib import admin
from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("task", "author", "created_date", "is_edited")
    list_filter = ("created_date", "is_edited")
    search_fields = ("content", "author__email", "task__title")
    ordering = ("-created_date",)
