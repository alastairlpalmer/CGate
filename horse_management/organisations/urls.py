from django.urls import path

from . import views

urlpatterns = [
    path('yards/switch/', views.switch_yard, name='switch_yard'),
]
