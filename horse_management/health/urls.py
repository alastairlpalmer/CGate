"""
URL configuration for health app.
"""

from django.urls import path

from . import farrier_yard_views, injury, injury_photos, injury_visits, treatments, views

urlpatterns = [
    # Health Dashboard
    path('', views.health_dashboard, name='health_dashboard'),
    # Old addresses. Each list is a tab of the Health page now, so these, and
    # the five list addresses below, open the tab (docs/HEALTH_ONE_PAGE_PLAN.md).
    path('vet/', views.health_tab_redirect('vet_visits')),
    path('conditions-and-worming/', views.health_tab_redirect('conditions')),

    # Bulk Actions
    path('bulk/form/', views.bulk_health_form, name='bulk_health_form'),
    path('bulk/apply/', views.bulk_health_apply, name='bulk_health_apply'),

    # Vaccinations
    path('vaccinations/', views.health_tab_redirect('vaccinations'), name='vaccination_list'),
    path('vaccinations/add/', views.VaccinationCreateView.as_view(), name='vaccination_create'),
    path('vaccinations/<int:pk>/edit/', views.VaccinationUpdateView.as_view(), name='vaccination_update'),

    # Vaccination Types
    path('vaccination-types/', views.VaccinationTypeListView.as_view(), name='vaccination_type_list'),
    path('vaccination-types/add/', views.VaccinationTypeCreateView.as_view(), name='vaccination_type_create'),
    path('vaccination-types/<int:pk>/edit/', views.VaccinationTypeUpdateView.as_view(), name='vaccination_type_update'),

    # Farrier
    # The Farrier tab of the Health page: records, visits from the farrier page, the list.
    path('farrier/', farrier_yard_views.farrier_hub, name='farrier_list'),
    # Visits recorded on the farrier's own page (docs/FARRIER_PAGE_PLAN.md, section 6).
    path('farrier-visits/', farrier_yard_views.provider_visit_list, name='provider_visit_list'),
    path('farrier-visits/qr/', farrier_yard_views.farrier_qr, name='farrier_qr'),
    path('farrier-visits/qr/regenerate/', farrier_yard_views.farrier_qr_regenerate, name='farrier_qr_regenerate'),
    path('farrier-visits/list/', farrier_yard_views.farrier_job_list, name='farrier_job_list'),
    path('farrier-visits/list/<int:pk>/remove/', farrier_yard_views.farrier_job_remove, name='farrier_job_remove'),
    path('farrier-visits/<int:pk>/', farrier_yard_views.provider_visit_detail, name='provider_visit_detail'),
    path('farrier-visits/<int:pk>/check/', farrier_yard_views.provider_visit_check, name='provider_visit_check'),
    path('farrier-visits/statement/<int:provider_pk>/<int:year>/<int:month>/',
         farrier_yard_views.provider_statement, name='provider_statement'),
    path('farrier-visits/statement/<int:provider_pk>/<int:year>/<int:month>/pay/',
         farrier_yard_views.provider_statement_pay, name='provider_statement_pay'),
    path('farrier/add/', views.FarrierCreateView.as_view(), name='farrier_create'),
    path('farrier/<int:pk>/edit/', views.FarrierUpdateView.as_view(), name='farrier_update'),

    # Worming
    path('worming/', views.health_tab_redirect('worming'), name='worming_list'),
    path('worming/add/', views.WormingCreateView.as_view(), name='worming_create'),
    path('worming/<int:pk>/edit/', views.WormingUpdateView.as_view(), name='worming_update'),

    # Egg Counts
    path('egg-counts/', views.health_tab_redirect('egg_counts'), name='egg_count_list'),
    path('egg-counts/add/', views.WormEggCountCreateView.as_view(), name='egg_count_create'),
    path('egg-counts/<int:pk>/edit/', views.WormEggCountUpdateView.as_view(), name='egg_count_update'),

    # Medical Conditions
    path('conditions/', views.health_tab_redirect('conditions'), name='condition_list'),
    path('measurements/add/', views.MeasurementCreateView.as_view(), name='measurement_create'),
    path('measurements/<int:pk>/edit/', views.MeasurementUpdateView.as_view(), name='measurement_update'),
    path('measurements/<int:pk>/delete/', views.measurement_delete, name='measurement_delete'),
    path('conditions/add/', views.MedicalConditionCreateView.as_view(), name='condition_create'),
    path('conditions/<int:pk>/edit/', views.MedicalConditionUpdateView.as_view(), name='condition_update'),
    # One form for an injury: the condition, the vet visit, the training status and the boards.
    path('injuries/<int:horse_pk>/add/', injury.injury_create, name='injury_create'),
    # One injury with its photos, and more photos for it (the injury pop-out on the horse page).
    path('injuries/<int:pk>/', injury_photos.injury_detail, name='injury_detail'),
    path('injuries/<int:pk>/photos/add/', injury_photos.injury_photos_add, name='injury_photos_add'),
    # Join a recorded vet visit of the horse to this injury or condition.
    path('injuries/<int:pk>/visits/join/', injury_visits.injury_visit_join, name='injury_visit_join'),
    # Care that the yard gives itself: a bandage, walking in hand (docs/INJURY_CARE_PLAN.md, 2.2).
    path('treatments/<int:horse_pk>/add/', treatments.treatment_create, name='treatment_create'),
    path('treatments/<int:pk>/edit/', treatments.treatment_update, name='treatment_update'),
    path('treatments/<int:pk>/delete/', treatments.treatment_delete, name='treatment_delete'),

    # Vet Visits
    path('vet-visits/', views.health_tab_redirect('vet_visits'), name='vet_visit_list'),
    path('vet-visits/add/', views.VetVisitCreateView.as_view(), name='vet_visit_create'),
    path('vet-visits/<int:pk>/edit/', views.VetVisitUpdateView.as_view(), name='vet_visit_update'),
    path('vet-visits/<int:pk>/delete/', views.vet_visit_delete, name='vet_visit_delete'),
    path('vet-visits/<int:pk>/clear-follow-up/', views.vet_follow_up_clear, name='vet_follow_up_clear'),

    # Breeding
    path('breeding/', views.BreedingRecordListView.as_view(), name='breeding_list'),
    path('breeding/add/', views.BreedingRecordCreateView.as_view(), name='breeding_create'),
    path('breeding/results/', views.breeding_results, name='breeding_results'),
    path('breeding/calendar/', views.breeding_calendar, name='breeding_calendar'),
    path('breeding/<int:pk>/watch/', views.breeding_watch_update, name='breeding_watch_update'),
    path('breeding/<int:pk>/foal/', views.breeding_foal_edit, name='breeding_foal_edit'),
    path('breeding/<int:pk>/wean/', views.breeding_wean, name='breeding_wean'),
    path('breeding/<int:pk>/foal/notes/add/', views.breeding_foal_note_add, name='breeding_foal_note_add'),
    path('breeding/foal/notes/<int:pk>/delete/', views.breeding_foal_note_delete, name='breeding_foal_note_delete'),
    path('breeding/<int:pk>/edit/', views.BreedingRecordUpdateView.as_view(), name='breeding_update'),
    path('breeding/<int:pk>/foaling/', views.breeding_foaling, name='breeding_foaling'),
    path('breeding/<int:pk>/scan/', views.breeding_scan, name='breeding_scan'),
    path('breeding/<int:pk>/covering/', views.breeding_covering_add, name='breeding_covering_add'),
    path('breeding/covering/<int:pk>/delete/', views.breeding_covering_delete, name='breeding_covering_delete'),
    path('breeding/scan/<int:pk>/delete/', views.breeding_scan_delete, name='breeding_scan_delete'),

    # Quick-add helpers
    path('quick-add-vet/', views.quick_add_vet, name='quick_add_vet'),
]
