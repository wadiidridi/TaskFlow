"""Enregistrement des modèles chatbot dans l'administration Django."""

from django.contrib import admin

from .models import ChatConversation, ChatMessage


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "content", "created_date")


@admin.register(ChatConversation)
class ChatConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "created_date", "updated_date")
    list_filter = ("created_date",)
    search_fields = ("title", "user__email")
    inlines = [ChatMessageInline]
