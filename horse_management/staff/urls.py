from django.urls import path

from . import hours_views, rota_views, views

urlpatterns = [
    path('', views.StaffListView.as_view(), name='staff_list'),
    path('add/', views.StaffCreateView.as_view(), name='staff_create'),
    path('<int:pk>/', views.StaffDetailView.as_view(), name='staff_detail'),
    path('<int:pk>/edit/', views.StaffUpdateView.as_view(), name='staff_update'),
    path('<int:pk>/delete/', views.staff_delete, name='staff_delete'),
    path('<int:pk>/export/', views.staff_export, name='staff_export'),
    path('<int:staff_pk>/certificates/add/', views.CertificateCreateView.as_view(), name='certificate_create'),
    path('certificates/<int:pk>/edit/', views.CertificateUpdateView.as_view(), name='certificate_update'),
    path('certificates/<int:pk>/delete/', views.certificate_delete, name='certificate_delete'),
    path('certificates/<int:pk>/open/', views.certificate_open, name='certificate_open'),
    # The rota (S3; feature staff).
    path('rota/', rota_views.rota_week, name='staff_rota'),
    # Hours and pay (S2; feature staff_hours).
    path('hours/', hours_views.week, name='staff_hours'),
    path('hours/month/', hours_views.month, name='staff_month'),
    path('hours/month/csv/', hours_views.month_csv, name='staff_month_csv'),
    path('hours/month/lock/', hours_views.month_lock, name='staff_month_lock'),
    path('hours/month/xero/', hours_views.month_xero, name='staff_month_xero'),
    path('hours/month/xero/setup/', hours_views.xero_setup, name='staff_xero_setup'),
    path('<int:pk>/hours/', hours_views.person_hours, name='staff_person_hours'),
    path('<int:pk>/hours/settings/', hours_views.HoursSettingsView.as_view(), name='staff_hours_settings'),
    path('<int:pk>/hours/opt-out/', hours_views.opt_out_open, name='staff_opt_out_open'),
]
