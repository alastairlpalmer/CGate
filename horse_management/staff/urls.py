from django.urls import path

from . import views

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
]
