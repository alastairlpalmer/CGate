from django.urls import path

from . import views

app_name = 'owner_updates'

urlpatterns = [
    path('updates/', views.inbox, name='inbox'),
    path('updates/draft/', views.draft_now, name='draft_now'),
    path('updates/send-all/', views.send_all, name='send_all'),
    path('updates/quick/', views.quick, name='quick'),
    path('updates/<int:pk>/edit/', views.edit, name='edit'),
    path('updates/<int:pk>/send/', views.send_one, name='send'),
    path('updates/<int:pk>/skip/', views.skip, name='skip'),
    path('updates/<int:pk>/shared/', views.shared, name='shared'),
    path('updates/races/', views.races, name='races'),
    path('updates/races/add/', views.race_form, name='race_add'),
    path('updates/races/<int:pk>/', views.race_form, name='race_edit'),
    path('updates/owners/<int:owner_pk>/stop-links/', views.stop_links, name='stop_links'),
    path('updates/owners/<int:owner_pk>/note/', views.owner_note, name='owner_note'),
    path('updates/owners/<int:owner_pk>/draft/', views.owner_draft, name='owner_draft'),
    path('updates/owners/<int:owner_pk>/send/', views.owner_send, name='owner_send'),
    # The owner's page, from the link in the email: no sign-in.
    path('o/<str:key>/', views.owner_page, name='owner_page'),
    path('o/<str:key>/photo/<int:photo_pk>/', views.owner_photo, name='owner_photo'),
    path('o/<str:key>/voice/<int:update_pk>/', views.owner_voice, name='owner_voice'),
]
