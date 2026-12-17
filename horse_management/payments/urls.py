"""Online payments. Every URL is 404 while PAYMENTS_ENABLED is off."""

from django.urls import path

from . import views

app_name = 'payments'

urlpatterns = [
    # The yard (signed in).
    path('payments/settings/', views.payment_settings, name='settings'),
    path('payments/connect/', views.connect, name='connect'),
    path('payments/connect/return/', views.onboarding_return, name='onboarding_return'),
    path('payments/connect/refresh/', views.onboarding_refresh, name='onboarding_refresh'),
    path('payments/dashboard/', views.open_dashboard, name='dashboard'),
    path('payments/invoices/<int:pk>/link/', views.invoice_link, name='invoice_link'),
    path('payments/invoices/<int:pk>/link/stop/', views.invoice_link_stop, name='invoice_link_stop'),
    # The provider's events (no sign-in; the signature is the check).
    path('payments/webhooks/stripe/', views.stripe_webhook, name='webhook_stripe'),
    # The payer, from the link (no sign-in).
    path('pay/<str:key>/', views.pay, name='pay'),
    path('pay/<str:key>/start/', views.pay_start, name='pay_start'),
    path('pay/<str:key>/done/', views.pay_done, name='pay_done'),
]
