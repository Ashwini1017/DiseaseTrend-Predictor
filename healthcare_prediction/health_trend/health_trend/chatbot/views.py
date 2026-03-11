from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from chatbot.models import ChatbotConversation, ChatMessage, ChatbotKnowledgeBase
from django.db.models import Q
import json
from difflib import SequenceMatcher
from datetime import datetime
from django.utils import timezone

def calculate_similarity(a, b):
    """Calculate string similarity ratio"""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

@login_required
def chatbot_view(request):
    """Chatbot interface"""
    # Get or create active conversation
    try:
        conversation = ChatbotConversation.objects.filter(
            user=request.user,
            is_active=True
        ).latest('started_at')
    except:
        conversation = None
    
    context = {
        'conversation': conversation,
    }
    return render(request, 'chatbot/chatbot.html', context)

@login_required
@require_http_methods(["POST"])
def send_message(request):
    """Handle user message and return bot response"""
    user_message = request.POST.get('message', '').strip()
    
    if not user_message:
        return JsonResponse({'success': False, 'error': 'Message cannot be empty'})
    
    # Get or create conversation
    conversation, _ = ChatbotConversation.objects.get_or_create(
        user=request.user,
        is_active=True,
        defaults={'title': f"Conversation on {datetime.now().strftime('%Y-%m-%d')}"}
    )
    
    # Store user message
    ChatMessage.objects.create(
        conversation=conversation,
        sender='USER',
        message=user_message
    )
    
    # Find best matching knowledge base entry
    knowledge_base = ChatbotKnowledgeBase.objects.filter(is_active=True)
    best_match = None
    max_similarity = 0
    
    for kb_entry in knowledge_base:
        # Check question match
        q_similarity = calculate_similarity(user_message, kb_entry.question)
        
        # Check keyword match
        keywords = [k.strip() for k in kb_entry.keywords.split(',')]
        keyword_matches = sum(1 for kw in keywords if kw.lower() in user_message.lower())
        
        # Combined score
        combined_score = (q_similarity * 0.7) + (min(keyword_matches / len(keywords), 1) * 0.3) if keywords else q_similarity
        
        if combined_score > max_similarity:
            max_similarity = combined_score
            best_match = kb_entry
    
    # Generate response
    if best_match and max_similarity >= best_match.confidence_threshold:
        bot_response = best_match.answer
    else:
        bot_response = """I'm not sure about that. You can try:
        - Asking about disease symptoms
        - Inquiring about prevention tips
        - Asking for available resources
        - Or speaking with our health professionals"""
    
    # Store bot response
    bot_msg = ChatMessage.objects.create(
        conversation=conversation,
        sender='BOT',
        message=bot_response
    )
    
    return JsonResponse({
        'success': True,
        'user_message': user_message,
        'bot_response': bot_response,
        'timestamp': bot_msg.timestamp.isoformat()
    })

@login_required
def conversation_history(request):
    """Get conversation history"""
    try:
        conversation = ChatbotConversation.objects.filter(
            user=request.user,
            is_active=True
        ).latest('started_at')
        
        messages = ChatMessage.objects.filter(
            conversation=conversation
        ).order_by('timestamp').values('sender', 'message', 'timestamp')
        
        return JsonResponse({
            'success': True,
            'messages': list(messages)
        })
    except:
        return JsonResponse({
            'success': False,
            'messages': []
        })

@login_required
@require_http_methods(["POST"])
def rate_response(request, message_id):
    """Rate chatbot response as helpful or not"""
    is_helpful = request.POST.get('helpful') == 'true'
    
    try:
        message = ChatMessage.objects.get(id=message_id, conversation__user=request.user, sender='BOT')
        message.is_helpful = is_helpful
        message.save()
        return JsonResponse({'success': True})
    except:
        return JsonResponse({'success': False, 'error': 'Message not found'})

@login_required
def end_conversation(request):
    """End current conversation"""
    try:
        conversation = ChatbotConversation.objects.get(
            user=request.user,
            is_active=True
        )
        conversation.is_active = False
        conversation.ended_at = timezone.now()
        conversation.save()
        return JsonResponse({'success': True})
    except:
        return JsonResponse({'success': False})
