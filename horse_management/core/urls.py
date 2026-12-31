"""
URL configuration for core app.
"""

from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.generic import RedirectView

from marketing import views as marketing_views

from . import views
from .views import exports as export_views
from .views import tag_scan

urlpatterns = [
    # Dashboard
    # The dashboard for a signed-in user; Home for a visitor (marketing).
    path('', marketing_views.root, name='dashboard'),
    path('_partials/dashboard/money/', views.dashboard_money, name='dashboard_money'),
    path('_partials/dashboard/calendar/', views.dashboard_calendar, name='dashboard_calendar'),
    path('_partials/dashboard/activity/', views.dashboard_activity, name='dashboard_activity'),
    path('setup-checklist/hide/', views.setup_checklist_hide, name='setup_checklist_hide'),
    path('calendar/add/', views.calendar_entry_add, name='calendar_entry_add'),
    # The old section pages: each opens the first page of its group
    # (core.sections, docs/SECTION_DASHBOARDS_PLAN.md 11).
    path('yard/', views.section_redirect, {'section': 'yard'}, name='yard_redirect'),
    path('office/', views.section_redirect, {'section': 'office'}, name='office_redirect'),
    path('manage/', views.section_redirect, {'section': 'manage'}, name='manage_redirect'),
    path('_partials/dashboard/charts/', views.dashboard_charts, name='dashboard_charts'),
    path('calendar/<int:pk>/', views.calendar_entry_edit, name='calendar_entry_edit'),
    path('dashboard/needs-action/dismiss/', views.attention_dismiss, name='attention_dismiss'),
    path('dashboard/needs-action/restore/', views.attention_restore, name='attention_restore'),
    path('_partials/quick-find/', views.quick_find, name='quick_find'),

    # The old Finances overview: its charts are on the Dashboard.
    path('finances/', views.finances, name='finances'),

    # Horses
    path('horses/', views.HorseListView.as_view(), name='horse_list'),
    path('horses/export.csv', export_views.horses_csv, name='horses_csv'),
    path('horses/add/', views.HorseCreateView.as_view(), name='horse_create'),
    path('horses/add/scan-passport/', views.horse_passport_scan, name='horse_passport_scan'),
    path('horses/new-arrival/', views.new_arrival, name='horse_new_arrival'),
    path('horses/new-arrival/check/', views.new_arrival_check, name='horse_new_arrival_check'),
    path('horses/identity-check/', views.horse_identity_check, name='horse_identity_check'),
    path('horses/<int:pk>/', views.HorseDetailView.as_view(), name='horse_detail'),
    # The QR code on a door tag (docs/DOOR_TAG_QR_PLAN.md): no sign-in.
    path('t/<str:key>/', tag_scan.horse_scan, name='horse_scan'),
    path('t/<str:key>/photo/', tag_scan.horse_scan_photo, name='horse_scan_photo'),
    path('horses/<int:pk>/edit/', views.HorseUpdateView.as_view(), name='horse_update'),
    path('horses/<int:pk>/quick-edit/', views.horse_quick_edit, name='horse_quick_edit'),
    path('horses/<int:pk>/quick-view/', views.horse_quick_view, name='horse_quick_view'),
    path('horses/<int:pk>/preview/', views.horse_preview, name='horse_preview'),
    path('horses/<int:pk>/scan-check/', views.horse_scan_check, name='horse_scan_check'),
    path('horses/<int:pk>/record/', views.horse_record_actions, name='horse_record_actions'),
    path('horses/<int:pk>/identity/', views.horse_identity, name='horse_identity'),
    path('horses/<int:pk>/identifiers/add/', views.horse_identifier_add, name='horse_identifier_add'),
    path('horses/<int:pk>/identifiers/<int:ident_pk>/edit/', views.horse_identifier_edit,
         name='horse_identifier_edit'),
    path('horses/<int:pk>/identifiers/<int:ident_pk>/delete/', views.horse_identifier_delete,
         name='horse_identifier_delete'),
    path('horses/<int:pk>/identifiers/<int:ident_pk>/restore/', views.horse_identifier_restore,
         name='horse_identifier_restore'),
    path('horses/<int:pk>/move/', views.horse_move, name='horse_move'),
    path('horses/<int:pk>/arrive/', views.horse_arrive, name='horse_arrive'),
    path('horses/<int:pk>/depart/', views.horse_depart, name='horse_depart'),
    path('horses/<int:pk>/departure-details/', views.horse_departure_details, name='horse_departure_details'),
    path('horses/<int:pk>/reactivate/', views.horse_reactivate, name='horse_reactivate'),
    path('horses/<int:pk>/confirm-departure/', views.confirm_departure, name='confirm_departure'),
    path('horses/<int:pk>/cancel-departure/', views.cancel_departure, name='cancel_departure'),
    path('horses/confirm-departures/', views.confirm_departures_bulk, name='confirm_departures_bulk'),
    path('horses/<int:pk>/ownership/', views.manage_ownership_shares, name='horse_ownership'),
    # The Diary card: dated notes about a horse (core/views/notes.py).
    path('horses/<int:pk>/notes/add/', views.horse_note_add, name='horse_note_add'),
    path('horses/notes/<int:pk>/delete/', views.horse_note_delete, name='horse_note_delete'),
    path('horses/<int:pk>/photos/add/', views.horse_photo_add, name='horse_photo_add'),
    path('horses/<int:pk>/photo/frame/', views.horse_photo_frame, name='horse_photo_frame'),
    path('horses/photos/<int:pk>/delete/', views.horse_photo_delete, name='horse_photo_delete'),
    path('horses/photos/<int:pk>/restore/', views.horse_photo_restore, name='horse_photo_restore'),
    path('horses/photos/<int:pk>/use-as-profile/', views.horse_photo_set_profile, name='horse_photo_set_profile'),

    # Owners
    path('owners/', views.OwnerListView.as_view(), name='owner_list'),
    path('owners/invoice-from/', views.owners_set_business, name='owners_set_business'),
    path('owners/export.csv', export_views.owners_csv, name='owners_csv'),
    path('owners/<int:pk>/data-export/', export_views.owner_data_export, name='owner_data_export'),
    path('owners/<int:pk>/erase/', export_views.owner_erase, name='owner_erase'),
    path('owners/<int:pk>/email-ok/', export_views.owner_email_ok, name='owner_email_ok'),
    path('owners/add/', views.OwnerCreateView.as_view(), name='owner_create'),
    path('owners/import/', views.owner_import_page, name='owner_import'),
    path('owners/import/save/', views.owner_import_save, name='owner_import_save'),
    path('owners/import/cancel/', views.owner_import_cancel, name='owner_import_cancel'),
    path('owners/import/template/', views.owner_import_template, name='owner_import_template'),
    path('owners/import/<int:pk>/undo/', views.owner_import_undo, name='owner_import_undo'),
    path('owners/import/yardman/', views.yardman_import_page, name='yardman_import'),
    path('owners/import/yardman/correct/', views.yardman_import_correct, name='yardman_import_correct'),
    path('owners/import/yardman/save/', views.yardman_import_save, name='yardman_import_save'),
    path('owners/import/yardman/cancel/', views.yardman_import_cancel, name='yardman_import_cancel'),
    path('owners/import/yardman/<int:pk>/undo/', views.yardman_import_undo, name='yardman_import_undo'),
    path('owners/import/yardman/switch/', views.yardman_switch_choose, name='yardman_switch_choose'),
    path('owners/<int:pk>/', views.OwnerDetailView.as_view(), name='owner_detail'),
    path('owners/<int:pk>/preview/', views.owner_preview, name='owner_preview'),
    path('owners/<int:pk>/edit/', views.OwnerUpdateView.as_view(), name='owner_update'),
    path('owners/<int:pk>/contact-notes/', views.owner_contact_notes, name='owner_contact_notes'),
    path('owners/<int:pk>/picture/', views.owner_picture, name='owner_picture'),
    path('owners/<int:pk>/picture/show/', views.owner_picture_show, name='owner_picture_show'),
    path('owners/<int:pk>/documents/', views.owner_documents, name='owner_documents'),
    path('owners/<int:pk>/archive/', views.owner_archive, name='owner_archive'),
    path('owners/<int:pk>/restore/', views.owner_restore, name='owner_restore'),
    path('owners/<int:pk>/delete/', views.owner_delete, name='owner_delete'),

    # Locations
    path('locations/', views.LocationListView.as_view(), name='location_list'),
    path('locations/add/', views.LocationCreateView.as_view(), name='location_create'),
    path('locations/grazing/', views.grazing_report_view, name='grazing_report'),
    path('locations/grass-mixes/add/', views.grass_mix_add, name='grass_mix_add'),
    path('locations/grass-mixes/<int:mix_pk>/edit/', views.grass_mix_edit, name='grass_mix_edit'),
    path('locations/add-barn/', views.BarnCreateView.as_view(), name='barn_create'),
    path('locations/<int:pk>/convert-to-barn/', views.location_convert_to_barn, name='location_convert_to_barn'),
    path('locations/stable-options/', views.stable_options, name='stable_options'),
    path('locations/<int:pk>/stables/add/', views.stables_add, name='stables_add'),
    path('locations/<int:pk>/stables/<int:stable_pk>/', views.stable_panel, name='stable_panel'),
    path('locations/<int:pk>/stables/<int:stable_pk>/assign/', views.stable_assign, name='stable_assign'),
    path('horses/<int:pk>/stable/', views.horse_stable, name='horse_stable'),
    path('horses/<int:pk>/turnout/', views.horse_turnout, name='horse_turnout'),
    path('locations/<int:pk>/turnout/', views.barn_turnout, name='barn_turnout'),
    path('horses/<int:pk>/stable/vacate/', views.horse_stable_vacate, name='horse_stable_vacate'),
    path('horses/<int:pk>/stable/swap/', views.horse_stable_swap, name='horse_stable_swap'),
    path('stables/stays/<int:pk>/undo/', views.stable_stay_undo, name='stable_stay_undo'),
    path('locations/<int:pk>/stables/add-gap/', views.stable_add_gap, name='stable_add_gap'),
    path('locations/<int:pk>/stables/<int:stable_pk>/edit/', views.stable_edit, name='stable_edit'),
    path('locations/<int:pk>/stables/<int:stable_pk>/delete/', views.stable_delete, name='stable_delete'),
    path('locations/<int:pk>/', views.LocationDetailView.as_view(), name='location_detail'),
    path('locations/<int:pk>/edit/', views.LocationUpdateView.as_view(), name='location_update'),
    path('locations/<int:pk>/preview/', views.location_preview, name='location_preview'),
    path('locations/<int:pk>/arrive/', views.log_arrival, name='location_arrive'),
    path('locations/<int:pk>/move-horses/', views.location_move_horses, name='location_move_horses'),
    path('horses/moves/undo/', views.group_move_undo, name='group_move_undo'),
    path('locations/<int:pk>/depart/', views.log_departure, name='location_depart'),
    path('locations/<int:pk>/set-usage/', views.set_location_usage, name='location_set_usage'),
    path('locations/<int:pk>/sowings/add/', views.field_sowing_add, name='field_sowing_add'),
    path('locations/<int:pk>/sowings/<int:sowing_pk>/delete/', views.field_sowing_delete, name='field_sowing_delete'),
    path('locations/<int:pk>/livestock/add/', views.livestock_add, name='livestock_add'),
    path('locations/<int:pk>/livestock/<int:group_pk>/edit/', views.livestock_edit, name='livestock_edit'),
    path('locations/<int:pk>/livestock/<int:group_pk>/delete/', views.livestock_delete, name='livestock_delete'),
    path('locations/<int:pk>/archive/', views.location_archive, name='location_archive'),
    path('locations/<int:pk>/restore/', views.location_restore, name='location_restore'),
    path('locations/<int:pk>/delete/', views.location_delete, name='location_delete'),
    path('sites/archive/', views.site_archive, name='site_archive'),
    path('sites/restore/', views.site_restore, name='site_restore'),
    path('sites/delete/', views.site_delete, name='site_delete'),
    path('sites/settings/', views.site_settings_edit, name='site_settings'),
    path('locations/parse-link/', views.location_parse_link, name='location_parse_link'),
    path('locations/import/', views.boundary_import_upload, name='boundary_import_upload'),
    path('locations/import/match/', views.boundary_import_match, name='boundary_import_match'),

    # Placements (create/edit still needed; the log is the horse list's
    # Movements tab, which is where the old /placements/ URL now lands)
    path('placements/', login_required(RedirectView.as_view(url='/horses/?tab=movements', permanent=False)), name='placement_list'),
    path('placements/add/', views.PlacementCreateView.as_view(), name='placement_create'),
    path('placements/<int:pk>/edit/', views.PlacementUpdateView.as_view(), name='placement_update'),
    path('placements/<int:pk>/delete/', views.placement_delete, name='placement_delete'),
    path('placements/<int:pk>/left/', views.expected_departure_left, name='expected_departure_left'),
    path('placements/<int:pk>/stays/', views.expected_departure_stays, name='expected_departure_stays'),

    # Documents (passport scans, insurance certs, …)
    path('documents/add/', views.document_create, name='document_create'),
    path('documents/<int:pk>/open/', views.document_open, name='document_open'),
    path('documents/<int:pk>/delete/', views.document_delete, name='document_delete'),
    path('documents/<int:pk>/restore/', views.document_restore, name='document_restore'),
]
