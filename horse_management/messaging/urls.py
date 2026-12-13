from django.urls import path

from . import views

urlpatterns = [
    # Each answers 404 until TELEGRAM_BOT_TOKEN and TELEGRAM_WEBHOOK_SECRET are set.
    path('messaging/telegram/webhook/', views.telegram_webhook, name='telegram_webhook'),
    path('accounts/telegram/', views.telegram_account, name='telegram_account'),
]
