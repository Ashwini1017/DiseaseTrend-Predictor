from django.contrib import admin
from chatbot.models import ChatbotConversation, ChatMessage, ChatbotKnowledgeBase

@admin.register(ChatbotConversation)
class ChatbotConversationAdmin(admin.ModelAdmin):
    list_display = ['user', 'started_at', 'ended_at', 'is_active', 'message_count']
    list_filter = ['is_active', 'started_at']
    search_fields = ['user__username']
    readonly_fields = ['started_at', 'ended_at']
    
    def message_count(self, obj):
        return obj.messages.count()
    message_count.short_description = 'Messages'


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'sender', 'timestamp', 'is_helpful']
    list_filter = ['sender', 'timestamp', 'is_helpful']
    search_fields = ['message', 'conversation__user__username']
    readonly_fields = ['timestamp', 'conversation']


@admin.register(ChatbotKnowledgeBase)
class ChatbotKnowledgeBaseAdmin(admin.ModelAdmin):
    list_display = ['question', 'category', 'is_active', 'created_at']
    list_filter = ['category', 'is_active', 'created_at']
    search_fields = ['question', 'answer', 'keywords']
    
    fieldsets = (
        ('Knowledge Items', {
            'fields': ('question', 'answer')
        }),
        ('Configuration', {
            'fields': ('category', 'keywords', 'confidence_threshold', 'is_active')
        }),
    )
