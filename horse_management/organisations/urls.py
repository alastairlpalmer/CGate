from django.urls import path

from . import views

urlpatterns = [
    path('yards/switch/', views.switch_yard, name='switch_yard'),
    path('support/', views.support_page, name='support_page'),
    path('support/start/', views.support_start, name='support_start'),
    path('support/end/', views.support_end, name='support_end'),
]
