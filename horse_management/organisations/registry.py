"""Each model of the app, and what multi-tenancy does with it.

The list is docs/MULTI_TENANCY_MODELS.md. A test (organisations/tests/
test_registry.py) fails when a model is not here, or when a yard model has
no ``organisation`` key (organisations/fields.py). So a model that is added later is put in a group
on the day it is added.

A history table (django-simple-history) and a proxy model follow the model
they copy, so they are not in the list.

An app can keep the list for its own models: a dict ``organisation_groups``
on its AppConfig, from model name to group. C-vet does this (cvet/apps.py),
so that no code outside cvet names its clinical models.
"""

from django.apps import apps
from django.conf import settings

# The yard's own data. Gets a required ``organisation`` key. Every query
# is for the current yard.
YARD_DATA = 'yard_data'
# One row for each yard, in place of one row for the whole install. Gets a
# required ``organisation`` key.
YARD_SETTINGS = 'yard_settings'
# The platform's, with a key that can be empty: a sign-in has no yard, a
# change to a yard's record has one.
PLATFORM_WITH_YARD = 'platform_with_yard'
# C-vet: kept for one practice by its ``practice`` key (cvet/access.py).
PRACTICE = 'practice'
# The person: the same at every yard they belong to.
PERSON = 'person'
# Replaced by Membership. No key.
REPLACED = 'replaced'
# One for the whole platform. No key.
PLATFORM = 'platform'
# The organisation, and who belongs to it. Read before the current yard is
# known, so never filtered by it.
TENANCY = 'tenancy'

GROUPS = (
    YARD_DATA, YARD_SETTINGS, PLATFORM_WITH_YARD, PRACTICE, PERSON, REPLACED, PLATFORM, TENANCY,
)

# Groups whose models carry the ``organisation`` key.
REQUIRED_KEY_GROUPS = frozenset({YARD_DATA, YARD_SETTINGS})
OPTIONAL_KEY_GROUPS = frozenset({PLATFORM_WITH_YARD})
KEY_GROUPS = REQUIRED_KEY_GROUPS | OPTIONAL_KEY_GROUPS

# The name of the key on every model in KEY_GROUPS.
KEY_FIELD = 'organisation'

MODEL_GROUPS = {
    # YARD_DATA (C-vet's link to a yard is in cvet/apps.py)
    'billing.ChargePayer': YARD_DATA,
    'billing.ChargeRequest': YARD_DATA,
    'billing.ExtraCharge': YARD_DATA,
    'billing.FeedOut': YARD_DATA,
    'billing.FeedStock': YARD_DATA,
    'billing.FeedType': YARD_DATA,
    'billing.ServiceItem': YARD_DATA,
    'billing.ServiceProvider': YARD_DATA,
    'billing.YardCost': YARD_DATA,
    'core.AttentionDismissal': YARD_DATA,
    'core.BillingBusiness': YARD_DATA,
    'core.CalendarEntry': YARD_DATA,
    'core.DashboardPreference': YARD_DATA,
    'core.Document': YARD_DATA,
    'core.FieldSowing': YARD_DATA,
    'core.GrassMix': YARD_DATA,
    'core.Horse': YARD_DATA,
    'core.HorseIdentifier': YARD_DATA,
    'core.HorseNote': YARD_DATA,
    'core.HorseTagLink': YARD_DATA,
    'core.HorseOwnership': YARD_DATA,
    'core.HorsePhoto': YARD_DATA,
    'core.LivestockGrazing': YARD_DATA,
    'core.Location': YARD_DATA,
    'core.LocationBoundaryHistory': YARD_DATA,
    'core.LocationUsagePeriod': YARD_DATA,
    'core.Owner': YARD_DATA,
    'core.OwnerImport': YARD_DATA,
    'core.YardmanImport': YARD_DATA,
    'core.OwnershipShare': YARD_DATA,
    'core.Placement': YARD_DATA,
    'core.PlacementPayer': YARD_DATA,
    'core.RatePrice': YARD_DATA,
    'core.RateType': YARD_DATA,
    'core.Role': YARD_DATA,
    'core.Stable': YARD_DATA,
    'core.StableStay': YARD_DATA,
    'core.Turnout': YARD_DATA,
    'health.BreedingRecord': YARD_DATA,
    'health.ConditionPhoto': YARD_DATA,
    'health.Covering': YARD_DATA,
    'health.FarrierJob': YARD_DATA,
    'health.FarrierNote': YARD_DATA,
    'health.FarrierVisit': YARD_DATA,
    'health.FoalNote': YARD_DATA,
    'health.HorseMeasurement': YARD_DATA,
    'health.MedicalCondition': YARD_DATA,
    'health.PregnancyScan': YARD_DATA,
    'health.ProviderVisit': YARD_DATA,
    'health.Treatment': YARD_DATA,
    'health.TreatmentPhoto': YARD_DATA,
    'health.Vaccination': YARD_DATA,
    'health.VaccinationType': YARD_DATA,
    'health.VetVisit': YARD_DATA,
    'health.VisitPhoto': YARD_DATA,
    'health.WormEggCount': YARD_DATA,
    'health.WormingTreatment': YARD_DATA,
    'invoicing.BulkInvoiceRun': YARD_DATA,
    'invoicing.ClientCredit': YARD_DATA,
    'invoicing.Invoice': YARD_DATA,
    'invoicing.InvoiceLineItem': YARD_DATA,
    'invoicing.Payment': YARD_DATA,
    'notifications.Notification': YARD_DATA,
    'notifications.PushSummarySent': YARD_DATA,
    'owner_updates.OwnerLink': YARD_DATA,
    'owner_updates.OwnerUpdate': YARD_DATA,
    'owner_updates.RaceEntry': YARD_DATA,
    'pedigree.ImportBatch': YARD_DATA,
    'pedigree.ImportRow': YARD_DATA,
    'pedigree.PedigreeHorse': YARD_DATA,
    'pedigree.PedigreeMerge': YARD_DATA,
    'pedigree.ProposedChange': YARD_DATA,
    'staff.Certificate': YARD_DATA,
    'staff.DayMark': YARD_DATA,
    'staff.EnteredWeek': YARD_DATA,
    'staff.MonthLock': YARD_DATA,
    'staff.MonthNote': YARD_DATA,
    'staff.Shift': YARD_DATA,
    'staff.StaffMember': YARD_DATA,
    'staff.WorkDay': YARD_DATA,
    'training.Activity': YARD_DATA,
    'training.DayNote': YARD_DATA,
    'training.HorseTraining': YARD_DATA,
    'training.Lot': YARD_DATA,
    'training.LotDay': YARD_DATA,
    'training.LotMember': YARD_DATA,
    'training.LotWeekPlan': YARD_DATA,
    'training.Rider': YARD_DATA,
    'training.TrainingNote': YARD_DATA,
    'training.Venue': YARD_DATA,
    'training.WorkType': YARD_DATA,
    'xero_integration.XeroContactMapping': YARD_DATA,
    'xero_integration.XeroEmployeeMapping': YARD_DATA,
    'xero_integration.XeroTimesheetPush': YARD_DATA,
    'xero_integration.XeroFoundInvoice': YARD_DATA,
    'xero_integration.XeroInvoiceSync': YARD_DATA,
    # YARD_SETTINGS
    'core.BusinessSettings': YARD_SETTINGS,
    'core.SiteSettings': YARD_SETTINGS,
    'training.TrainingSettings': YARD_SETTINGS,
    'xero_integration.XeroConnection': YARD_SETTINGS,
    # PLATFORM_WITH_YARD
    'core.AuditEvent': PLATFORM_WITH_YARD,
    'core.FailedTask': PLATFORM_WITH_YARD,
    'core.ScheduledRun': PLATFORM_WITH_YARD,
    # PERSON
    'core.GoogleIdentity': PERSON,
    'core.AppleIdentity': PERSON,
    'core.UserProfile': PERSON,
    'notifications.NotificationPreference': PERSON,
    'notifications.NotificationTopicPreference': PERSON,
    'notifications.PushSettings': PERSON,
    'notifications.PushSubscription': PERSON,
    'notifications.AppPushDevice': PERSON,
    # REPLACED
    'core.UserRole': REPLACED,
    'core.MFAExemption': REPLACED,
    # PLATFORM
    'core.BackupRun': PLATFORM,
    'marketing.ContactMessage': PLATFORM,
    'marketing.NewsletterSignup': PLATFORM,
    'notifications.PushKey': PLATFORM,
    # TENANCY
    'organisations.Membership': TENANCY,
    'organisations.Organisation': TENANCY,
}

def label(model):
    """'app_label.ModelName' for a model class."""
    return f'{model._meta.app_label}.{model.__name__}'


def source_model(model):
    """The model that ``model`` copies: its own for a history table or a
    proxy, else ``model`` itself."""
    model = getattr(model, 'instance_type', None) or model
    return model._meta.concrete_model


def app_model_groups():
    """The groups that apps keep for their own models (``organisation_groups``)."""
    groups = {}
    for app_config in apps.get_app_configs():
        for model_name, group in getattr(app_config, 'organisation_groups', {}).items():
            groups[f'{app_config.label}.{model_name}'] = group
    return groups


def all_model_groups():
    """MODEL_GROUPS with the groups that apps keep. A model in both is an error."""
    from_apps = app_model_groups()
    both = sorted(set(MODEL_GROUPS) & set(from_apps))
    if both:
        raise ValueError(f"In MODEL_GROUPS and in an app's organisation_groups: {both}")
    return {**MODEL_GROUPS, **from_apps}


def group_of(model):
    """The group of a model, or None if it is not in the list."""
    return all_model_groups().get(label(source_model(model)))


def is_project_app(app_config):
    """True for an app of this project, not one that pip installed."""
    path = str(app_config.path)
    return path.startswith(str(settings.BASE_DIR)) and 'site-packages' not in path


def project_models():
    """Every concrete model of the project's apps, history tables included."""
    return [
        model
        for app_config in apps.get_app_configs()
        if is_project_app(app_config)
        for model in app_config.get_models()
    ]
