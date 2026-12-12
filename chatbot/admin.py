from django.contrib import admin

from .models import ChatMessage


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user_message", "short_reply")
    search_fields = ("user_message", "bot_reply")
    readonly_fields = ("session_key", "user_message", "bot_reply", "created_at")

    @admin.display(description="Reply")
    def short_reply(self, obj):
        return obj.bot_reply[:80]
