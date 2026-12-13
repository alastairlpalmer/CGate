from django.urls import path

from . import views

app_name = 'racing'

urlpatterns = [
    path('owners/<int:owner_pk>/colours/', views.colours_edit, name='colours_edit'),
    path('owners/<int:owner_pk>/colours/preview/', views.colours_preview, name='colours_preview'),
    path('owners/<int:owner_pk>/colours/remove/', views.colours_remove, name='colours_remove'),
]
