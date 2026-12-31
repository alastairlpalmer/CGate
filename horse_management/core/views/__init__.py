"""
Views for core app — split by domain.

All views are re-exported here so that urls.py imports remain unchanged.
"""

from .dashboard import (  # noqa: F401
    attention_dismiss, attention_restore, dashboard, dashboard_activity, dashboard_calendar, dashboard_money, quick_find,
    setup_checklist_hide,
    section_redirect,
)
from .analytics_proxy import posthog_proxy  # noqa: F401
from .owner_import import (  # noqa: F401
    owner_import_cancel, owner_import_page, owner_import_save, owner_import_template, owner_import_undo,
)
from .yardman_import import (  # noqa: F401
    yardman_import_cancel, yardman_import_correct, yardman_import_page, yardman_import_save,
    yardman_import_undo, yardman_switch_choose,
)
from .calendar_entries import calendar_entry_add, calendar_entry_edit  # noqa: F401
from .boundary_import import boundary_import_match, boundary_import_upload  # noqa: F401
from .documents import document_create, document_delete, document_open, document_restore  # noqa: F401
from .finances import dashboard_charts, finances  # noqa: F401
from .notes import horse_note_add, horse_note_delete  # noqa: F401
from .photos import horse_photo_add, horse_photo_delete, horse_photo_frame, horse_photo_restore, horse_photo_set_profile  # noqa: F401
from .horses import (  # noqa: F401
    HorseCreateView,
    horse_passport_scan,
    HorseDetailView,
    HorseListView,
    HorseUpdateView,
    cancel_departure,
    confirm_departure,
    confirm_departures_bulk,
    expected_departure_left,
    expected_departure_stays,
    horse_arrive,
    horse_depart,
    horse_departure_details,
    horse_move,
    horse_identifier_add,
    horse_identifier_delete,
    horse_identifier_restore,
    horse_identity_check,
    horse_identifier_edit,
    horse_quick_edit,
    horse_preview,
    horse_quick_view,
    horse_reactivate,
    horse_scan_check,
    horse_identity,
    horse_record_actions,
    manage_ownership_shares,
    new_arrival,
    new_arrival_check,
)
from .grazing import (  # noqa: F401
    field_sowing_add, field_sowing_delete, grass_mix_add, grass_mix_edit, grazing_report_view,
    livestock_add, livestock_delete, livestock_edit,
)
from .locations import (  # noqa: F401
    BarnCreateView,
    group_move_undo,
    LocationCreateView,
    LocationDetailView,
    LocationListView,
    location_preview,
    LocationUpdateView,
    location_archive,
    location_convert_to_barn,
    location_delete,
    location_parse_link,
    location_restore,
    location_move_horses,
    log_arrival,
    log_departure,
    set_location_usage,
    stable_add_gap,
    stable_delete,
    stable_edit,
    stables_add,
    site_archive,
    site_delete,
    site_restore,
    site_settings_edit,
)
from .stables import (  # noqa: F401
    horse_stable,
    horse_stable_swap,
    horse_stable_vacate,
    stable_assign,
    stable_options,
    stable_panel,
    stable_stay_undo,
)
from .turnout import barn_turnout, horse_turnout  # noqa: F401
from .owners import (  # noqa: F401
    owners_set_business,
    OwnerCreateView,
    OwnerDetailView,
    OwnerListView,
    OwnerUpdateView,
    owner_archive,
    owner_contact_notes,
    owner_documents,
    owner_delete,
    owner_preview,
    owner_restore,
)
from .owner_picture import owner_picture, owner_picture_show  # noqa: F401
from .placements import (  # noqa: F401
    PlacementCreateView,
    PlacementUpdateView,
    placement_delete,
)
from .settings import (  # noqa: F401
    app_settings,
    dashboard_toggle,
    reminder_toggle,
    health_check,
    web_health_check,
    rate_type_create,
    rate_type_update,
    service_item_create,
    service_item_update,
)
from .users import (  # noqa: F401
    user_create,
    user_update,
)
from .roles import (  # noqa: F401
    role_create,
    role_delete,
    role_update,
)
