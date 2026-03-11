from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    path('', views.chatbot_view, name='chatbot'),
    path('send-message/', views.send_message, name='send_message'),
    path('history/', views.conversation_history, name='history'),
    path('rate/<int:message_id>/', views.rate_response, name='rate'),
    path('end/', views.end_conversation, name='end'),
]
