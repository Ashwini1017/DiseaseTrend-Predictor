from django.db import models
from django.contrib.auth.models import User

class ChatbotConversation(models.Model):
    """Store chatbot conversations for analysis and improvement"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chatbot_conversations')
    title = models.CharField(max_length=255, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Conversation with {self.user.username}"

    class Meta:
        verbose_name = "Chatbot Conversation"
        verbose_name_plural = "Chatbot Conversations"
        ordering = ['-started_at']


class ChatMessage(models.Model):
    """Store individual chat messages"""
    SENDER_CHOICES = [
        ('USER', 'User'),
        ('BOT', 'Bot'),
    ]

    conversation = models.ForeignKey(ChatbotConversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.CharField(max_length=10, choices=SENDER_CHOICES)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    sentiment = models.CharField(
        max_length=20,
        choices=[('POSITIVE', 'Positive'), ('NEUTRAL', 'Neutral'), ('NEGATIVE', 'Negative')],
        null=True,
        blank=True
    )
    is_helpful = models.BooleanField(null=True, blank=True)  # User feedback

    def __str__(self):
        return f"{self.sender}: {self.message[:50]}"

    class Meta:
        verbose_name = "Chat Message"
        verbose_name_plural = "Chat Messages"
        ordering = ['timestamp']


class ChatbotKnowledgeBase(models.Model):
    """Knowledge base for chatbot Q&A"""
    question = models.TextField()
    answer = models.TextField()
    category = models.CharField(
        max_length=100,
        choices=[
            ('DISEASE_INFO', 'Disease Information'),
            ('PREVENTION', 'Prevention Tips'),
            ('SYMPTOMS', 'Symptoms & Diagnosis'),
            ('RESOURCES', 'Available Resources'),
            ('ALERTS', 'Alert Information'),
            ('GENERAL', 'General Information'),
        ]
    )
    keywords = models.CharField(max_length=255, help_text="Comma-separated keywords")
    confidence_threshold = models.FloatField(default=0.7)  # Minimum similarity score
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.question[:100]

    class Meta:
        verbose_name = "Chatbot Knowledge Base"
        verbose_name_plural = "Chatbot Knowledge Base Entries"
