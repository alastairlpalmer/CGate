"""
URL configuration for invoicing app.
"""

from django.urls import path

from . import bulk_views, credit_views, views

urlpatterns = [
    path('', views.InvoiceListView.as_view(), name='invoice_list'),
    path('create/', views.invoice_create, name='invoice_create'),
    path('generate/', views.invoice_generate_monthly, name='invoice_generate'),
    path('bulk/', bulk_views.bulk_invoices, name='bulk_invoices'),
    path('bulk/list/', bulk_views.bulk_list, name='bulk_list'),
    path('bulk/row/', bulk_views.bulk_row, name='bulk_row'),
    path('bulk/billed-until/<int:owner_pk>/', bulk_views.bulk_billed_until, name='bulk_billed_until'),
    path('check/', bulk_views.invoice_check, name='invoice_check'),
    path('check/<int:pk>/', bulk_views.invoice_check_one, name='invoice_check_one'),
    path('preview/', views.invoice_preview, name='invoice_preview'),
    path('<int:pk>/', views.InvoiceDetailView.as_view(), name='invoice_detail'),
    path('<int:pk>/pane/', views.invoice_pane, name='invoice_pane'),
    path('<int:pk>/edit/', views.InvoiceUpdateView.as_view(), name='invoice_update'),
    path('<int:pk>/delete/', views.invoice_delete, name='invoice_delete'),
    path('<int:pk>/pdf/', views.invoice_pdf, name='invoice_pdf'),
    path('<int:pk>/csv/', views.invoice_csv, name='invoice_csv'),
    path('<int:pk>/send/', views.invoice_send, name='invoice_send'),
    path('<int:pk>/mark-paid/', views.invoice_mark_paid, name='invoice_mark_paid'),
    path('<int:pk>/send-reminder/', views.invoice_send_reminder, name='invoice_send_reminder'),
    path('export-csv/', views.invoice_export_csv, name='invoice_export_csv'),
    path('close/', views.invoice_close, name='invoice_close'),
    path('<int:pk>/reopen/', views.invoice_reopen, name='invoice_reopen'),
    path('bulk-action/', views.invoice_bulk_action, name='invoice_bulk_action'),
    path('<int:pk>/payments/add/', views.payment_create, name='payment_create'),
    path('payments/<int:pk>/void/', views.payment_void, name='payment_void'),
    path('<int:pk>/credit-notes/add/', views.credit_note_create, name='credit_note_create'),
    path('credit-notes/<int:pk>/pdf/', views.credit_note_pdf, name='credit_note_pdf'),
    path('payments/<int:pk>/unvoid/', views.payment_unvoid, name='payment_unvoid'),
    path('<int:pk>/use-credit/', credit_views.invoice_use_credit, name='invoice_use_credit'),
    path('credit/owner/<int:owner_pk>/add/', credit_views.credit_add, name='credit_add'),
    path('credit/owner/<int:owner_pk>/refresh/', credit_views.credit_refresh, name='credit_refresh'),
    path('credit/owner/<int:owner_pk>/xero-contact/', credit_views.credit_xero_contact, name='credit_xero_contact'),
    path('credit/<int:pk>/remove/', credit_views.credit_remove, name='credit_remove'),
    path('credit/<int:pk>/settle/', credit_views.credit_settle, name='credit_settle'),
    path('credit/<int:pk>/check-again/', credit_views.credit_bring_back, name='credit_bring_back'),
    path('debtors/', views.aged_debtors, name='aged_debtors'),
    path('livery-check/', views.livery_check, name='livery_check'),
    path('livery-check/banner/', views.livery_check_banner, name='livery_check_banner'),
    path('livery-check/<int:invoice_pk>/<int:horse_pk>/add/', views.livery_check_add, name='livery_check_add'),
    path('reconciliation/', views.reconciliation, name='reconciliation'),
    path('statements/<int:owner_pk>/', views.owner_statement, name='owner_statement'),
    path('statements/<int:owner_pk>/pdf/', views.owner_statement_pdf, name='owner_statement_pdf'),
    path('statements/<int:owner_pk>/email/', views.owner_statement_email, name='owner_statement_email'),
]
