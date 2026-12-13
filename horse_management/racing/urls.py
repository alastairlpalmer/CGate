from django.urls import path

from . import views

app_name = 'racing'

urlpatterns = [
    path('owners/<int:owner_pk>/colours/', views.colours_edit, name='colours_edit'),
    path('owners/<int:owner_pk>/colours/preview/', views.colours_preview, name='colours_preview'),
    path('owners/<int:owner_pk>/colours/remove/', views.colours_remove, name='colours_remove'),
    path('horses/<int:horse_pk>/door-tag/', views.door_tag_edit, name='door_tag_edit'),
    path('horses/<int:horse_pk>/door-tag/preview/', views.door_tag_preview, name='door_tag_preview'),
    path('horses/<int:horse_pk>/door-tag/pdf/', views.door_tag_pdf, name='door_tag_pdf'),
]
