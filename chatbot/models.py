from django.db import models


class ChatMessage(models.Model):
    """Log of chatbot conversations, so staff can see what citizens ask
    and improve the knowledge base."""

    session_key = models.CharField(max_length=40, db_index=True)
    user_message = models.TextField()
    bot_reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} — {self.user_message[:50]}"
