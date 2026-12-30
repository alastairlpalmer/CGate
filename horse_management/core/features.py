"""Registry of gateable feature areas for the Role Suite.

Single source of truth for feature keys, labels, matrix grouping, and which
access levels each feature supports. Consumed by ``Role.resolved_access()``
(defaults + clamping), the enforcement layer (``core.permissions``), the
role matrix editor, and the ``feature_access`` template context.

Access levels form an ordered ladder:
  - ``hidden`` : feature absent from nav; direct URLs redirect away
  - ``view``   : read pages render, write affordances hidden, POSTs denied
  - ``full``   : everything

Features with ``supports_view: False`` are binary (Hidden / Full access) —
a "view only" state is meaningless for them (e.g. the Settings forms or the
Xero connect/push actions). A stored ``view`` on a binary feature clamps to
``hidden``.
"""

LEVEL_HIDDEN = "hidden"
LEVEL_VIEW = "view"
LEVEL_FULL = "full"

LEVELS = (LEVEL_HIDDEN, LEVEL_VIEW, LEVEL_FULL)
LEVEL_ORDER = {LEVEL_HIDDEN: 0, LEVEL_VIEW: 1, LEVEL_FULL: 2}

LEVEL_LABELS = {
    LEVEL_HIDDEN: "Hidden",
    LEVEL_VIEW: "View only",
    LEVEL_FULL: "Full access",
}

GROUPS = ("Overview", "Manage", "Finance", "Admin")

FEATURES = [
    {
        "key": "dashboard",
        "label": "Dashboard",
        "group": "Overview",
        "supports_view": False,
        "description": "Home dashboard, quick find and health alerts.",
    },
    {
        "key": "horses",
        "label": "Horses",
        "group": "Manage",
        "supports_view": True,
        "description": "Horse records, photos, documents, ownership and arrivals/departures.",
    },
    {
        "key": "horse_notes",
        "label": "Add horse notes and photos",
        "group": "Manage",
        "supports_view": False,
        "description": "Add Diary notes and photos to a horse, and delete their own. For a role with "
                       "View only on Horses. Not needed with full access to Horses.",
    },
    {
        "key": "owners",
        "label": "Owners",
        "group": "Manage",
        "supports_view": True,
        "description": "Owner contact records and their horses.",
    },
    {
        "key": "locations",
        "label": "Locations",
        "group": "Manage",
        "supports_view": True,
        "description": "Fields, barns and stables, placements, moves and usage changes.",
    },
    {
        "key": "health",
        "label": "Health",
        "group": "Manage",
        "supports_view": True,
        "description": "Vaccinations, farrier, worming, egg counts, conditions and vet visits.",
    },
    {
        "key": "breeding",
        "label": "Breeding",
        "group": "Manage",
        "supports_view": True,
        "description": "Breeding and foaling records.",
    },
    {
        "key": "feed",
        "label": "Feed",
        "group": "Manage",
        "supports_view": True,
        "description": "Feed stock levels and feeding-out records.",
    },
    {
        "key": "training",
        "label": "Training",
        "group": "Manage",
        "supports_view": True,
        "description": "Work types and the training log for each horse.",
    },
    {
        "key": "farrier_portal",
        "label": "Farrier visit page",
        "group": "Manage",
        "supports_view": False,
        "description": "The farrier's own phone page: today's visit, their prices and their visits. "
                       "Give it to the Farrier role only; staff do not need it.",
    },
    {
        "key": "cvet",
        "label": "C-vet (vet's app)",
        "group": "Manage",
        "supports_view": False,
        "description": "The vet's own app, for a login that works for the veterinary practice. "
                       "Give it to the Vet role only. The login must also be a member of the "
                       "practice. Yard staff do not need it and it shows them no clinical notes.",
    },
    {
        "key": "staff",
        "label": "Staff",
        "group": "Manage",
        "supports_view": True,
        "description": "The people who work at the yard. View shows names, jobs, phones and "
                       "certificates. Full also shows emergency contacts and notes, and can "
                       "add and change staff.",
    },
    {
        # Kept apart from Staff, so a yard manager can see the phone list
        # without the pay (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, 6.2).
        "key": "staff_hours",
        "label": "Staff hours and pay",
        "group": "Manage",
        "supports_view": True,
        "description": "The hours each person worked, their holiday and days off, and what "
                       "they were paid. View shows them and the month for payroll. Full can "
                       "type hours, link payments to a person, and lock a month.",
    },
    {
        "key": "finances",
        "label": "Finances overview",
        "group": "Finance",
        "supports_view": False,
        "description": "The revenue, costs and capacity charts on the Dashboard. "
                       "They also need Dashboard.",
    },
    {
        "key": "invoices",
        "label": "Invoices",
        "group": "Finance",
        "supports_view": True,
        "description": "Invoices, payments, owner statements and aged debtors.",
    },
    {
        "key": "costs",
        "label": "Costs",
        "group": "Finance",
        "supports_view": True,
        "description": "Yard running costs.",
    },
    {
        "key": "charges",
        "label": "Charges",
        "group": "Finance",
        "supports_view": True,
        "description": "Billable extra charges (vet, farrier, feed…).",
    },
    {
        "key": "charge_requests",
        "label": "Request charges",
        "group": "Finance",
        "supports_view": False,
        "description": "Put in a charge, or a cost on a health record or a feed-out, for a person "
                       "with full access to Charges to approve. Shows only the person's own "
                       "requests and the price list. Not needed with full access to Charges.",
    },
    {
        "key": "xero",
        "label": "Xero integration",
        "group": "Finance",
        "supports_view": True,
        "description": "View gives read-only sync status on invoices; "
                       "full also connects/disconnects Xero and pushes invoices.",
    },
    {
        "key": "settings",
        "label": "Business settings",
        "group": "Admin",
        "supports_view": False,
        "description": "Business details, rate types, vaccination types, providers and data management.",
    },
    {
        "key": "users",
        "label": "Users & Roles",
        "group": "Admin",
        "supports_view": False,
        "description": "Manage login accounts, roles and their access levels.",
    },
]

FEATURES_BY_KEY = {f["key"]: f for f in FEATURES}

# Fail-safe: an empty/unknown access map resolves to nothing visible.
DEFAULT_LEVELS = {f["key"]: LEVEL_HIDDEN for f in FEATURES}

ALL_FULL = {f["key"]: LEVEL_FULL for f in FEATURES}


def clamp_level(feature_key, level):
    """Coerce a stored level to one this feature legally supports."""
    if level not in LEVEL_ORDER:
        return DEFAULT_LEVELS[feature_key]
    if level == LEVEL_VIEW and not FEATURES_BY_KEY[feature_key]["supports_view"]:
        return LEVEL_HIDDEN
    return level
