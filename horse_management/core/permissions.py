"""Role Suite enforcement: per-feature access checks for views and templates.

The single authorization seam for the app (successor to the old is_staff
Admin/Viewer scheme). Views declare the feature area they belong to and the
level they need:

    class InvoiceCreateView(FeatureAccessMixin, CreateView):
        feature = 'invoices'                 # access_level defaults to 'full'

    @feature_required('invoices', LEVEL_VIEW)
    def invoice_pdf(request, pk): ...

Denials for logged-in users redirect to the dashboard with a message (or to
Settings when the dashboard itself is hidden); HTMX and non-GET requests get
a 403 instead, since a redirect would corrupt partial swaps or silently
re-target form posts. Anonymous users get the normal login redirect.
"""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

from .features import (  # noqa: F401  (re-exported for call sites)
    ALL_FULL,
    DEFAULT_LEVELS,
    FEATURES,
    FEATURES_BY_KEY,
    LEVEL_FULL,
    LEVEL_HIDDEN,
    LEVEL_ORDER,
    LEVEL_VIEW,
)

DENIED_MESSAGE = (
    "Your role doesn't include access to that area — "
    "ask an administrator to update it in Settings → Users & Roles."
)


def access_map(user):
    """The user's resolved feature→level map in the current yard.

    Read from the role of the user's membership in that yard
    (organisations/roles.py), and kept on the user object for each yard.
    A superuser gets no access by itself: only through a role, like
    everyone else (plan, wave 2, decision 1). Anonymous users and users
    with no role in the yard resolve to all-hidden.
    """
    return _for_current_yard(user)[0]


def role_for(user):
    """The user's ``Role`` in the current yard, or None (kept with access_map)."""
    return _for_current_yard(user)[2]


def remember_role(user, role, organisation_id):
    """Keep ``role`` on ``user`` as their role in that yard.

    ``organisations.roles.remember_roles`` uses it to find the roles of a
    list of people with one query.
    """
    if role is None:
        result, role_name = dict(DEFAULT_LEVELS), "No role"
    else:
        result, role_name = role.resolved_access(), role.name
    _kept(user)[organisation_id] = (result, role_name, role)


def remember_access(user, organisation_id, access, role_name, role):
    """Keep ``access`` on ``user`` as their access in that yard (support
    login: organisations/support.py)."""
    _kept(user)[organisation_id] = (dict(access), role_name, role)


def forget_access(user):
    """Remove the kept roles from ``user``, after their role changed."""
    try:
        del user._access_by_yard
    except AttributeError:
        pass


def _kept(user):
    # getattr and setattr, not __dict__: request.user is a lazy object,
    # which passes them to the user.
    kept = getattr(user, '_access_by_yard', None)
    if kept is None:
        kept = {}
        user._access_by_yard = kept
    return kept


def _for_current_yard(user):
    from organisations.fields import yard_or_default_id

    yard = yard_or_default_id()
    kept = _kept(user)
    if yard not in kept:
        if not user.is_authenticated:
            kept[yard] = (dict(DEFAULT_LEVELS), "", None)
        else:
            from organisations.roles import role_in_yard
            remember_role(user, role_in_yard(user, organisation_id=yard), yard)
    return kept[yard]


def has_feature_access(user, feature, level=LEVEL_VIEW):
    """True if the user's level for ``feature`` is at least ``level``.

    Unknown feature keys raise KeyError — a typo in a view declaration should
    fail loudly, not silently deny (or worse, allow).
    """
    required = LEVEL_ORDER[level]
    actual = LEVEL_ORDER[access_map(user)[feature]]
    return actual >= required


def can_add_to_horse(user):
    """May this person add a Diary note or a photo to a horse?

    Full on Horses includes it. A role that only reads Horses (Yard staff)
    needs "Add horse notes and photos".
    """
    return has_feature_access(user, 'horses', LEVEL_FULL) or (
        has_feature_access(user, 'horses', LEVEL_VIEW)
        and has_feature_access(user, 'horse_notes', LEVEL_FULL)
    )


def can_delete_from_horse(user, added_by_id):
    """May this person delete a Diary note or a photo of a horse? Full on
    Horses: each one. A role that can only add: the ones they added."""
    return has_feature_access(user, 'horses', LEVEL_FULL) or (
        added_by_id is not None and added_by_id == user.pk and can_add_to_horse(user)
    )


def add_to_horse_required(view_func):
    """The guard of the views that add a note or a photo to a horse, and
    delete one (which then asks ``can_delete_from_horse``)."""
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not can_add_to_horse(request.user):
            return deny(request)
        return view_func(request, *args, **kwargs)
    return _wrapped


def documents_for(user, documents, level=LEVEL_VIEW):
    """The rows of ``documents`` that ``user`` may see (or change, with
    LEVEL_FULL). An owner's documents follow Owners; a horse's, Horses. The
    views that open or change one document ask the same
    (``core.views.documents._document_feature``)."""
    if not has_feature_access(user, 'owners', level):
        documents = documents.filter(horse__isnull=False)
    if not has_feature_access(user, 'horses', level):
        documents = documents.filter(horse__isnull=True)
    return documents


def is_provider_only(user):
    """True for a visiting professional's login (the Farrier role).

    Such a user may open the farrier page and nothing else of the app:
    Full on ``farrier_portal`` and no dashboard. Staff roles that also
    have the farrier page (an administrator testing it) keep their
    dashboard, so this stays False for them. ``ProviderPortalMiddleware``
    fences these users in; see docs/FARRIER_PAGE_PLAN.md, section 4.
    """
    if not getattr(user, 'is_authenticated', False):
        return False
    levels = access_map(user)
    return (
        levels.get('farrier_portal') == LEVEL_FULL
        and levels.get('dashboard') == LEVEL_HIDDEN
    )


def deny(request):
    """The shared insufficient-access response for logged-in users."""
    if getattr(request, 'htmx', False) or request.method != 'GET':
        raise PermissionDenied
    if is_provider_only(request.user):
        # A farrier who follows an old link goes back to their page, with
        # no error: the staff pages are not meant for them at all.
        return redirect('farrier:today')
    messages.error(request, DENIED_MESSAGE)
    # The person's first page: the Dashboard; for a role without it, the
    # first page it can open; failing that, Settings, which always renders
    # at least the Account section (core.sections.home_url,
    # docs/SECTION_DASHBOARDS_PLAN.md 11).
    from .sections import home_url
    return redirect(home_url(request.user))


class FeatureAccessMixin(LoginRequiredMixin):
    """CBV guard: require ``access_level`` on ``feature``.

    Built on plain LoginRequiredMixin (not UserPassesTestMixin) so the
    denial response is ours: redirect-with-message rather than 403.
    """

    feature = None
    access_level = LEVEL_FULL

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not has_feature_access(request.user, self.feature, self.access_level):
            return deny(request)
        return super().dispatch(request, *args, **kwargs)


def feature_required(feature, level=LEVEL_FULL):
    """FBV guard: ``@feature_required('invoices', LEVEL_VIEW)``."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if not has_feature_access(request.user, feature, level):
                return deny(request)
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


class SettingsReturnMixin:
    """A form opened from the Settings page goes back to the Settings page.

    Service providers, vaccination types and locations each have a list
    page of their own, and their forms return to it. The Settings page
    lists them too. Its links add ``?from=settings``; the form then saves,
    cancels and steps back to Settings, in the group it was opened from
    (``settings_group``). The value is a fixed word, never an address, so
    it cannot send the reader to another site.
    """

    settings_group = ''

    def opened_from_settings(self):
        return self.request.GET.get('from') == 'settings'

    def settings_url(self):
        from django.urls import reverse
        url = reverse('app_settings')
        return f'{url}#{self.settings_group}' if self.settings_group else url

    def get_success_url(self):
        if self.opened_from_settings():
            return self.settings_url()
        return super().get_success_url()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['from_settings'] = self.opened_from_settings()
        context['settings_group'] = self.settings_group
        return context


class _FeatureLevels:
    """Template-friendly bools for one feature: ``.view`` / ``.full``."""

    __slots__ = ('view', 'full')

    def __init__(self, level):
        order = LEVEL_ORDER[level]
        self.view = order >= LEVEL_ORDER[LEVEL_VIEW]
        self.full = order >= LEVEL_ORDER[LEVEL_FULL]


class FeatureAccess:
    """Lazy per-request wrapper: ``feature_access.invoices.full`` in templates."""

    def __init__(self, user):
        self._user = user

    @property
    def add_to_horse(self):
        """``feature_access.add_to_horse``: may add a note or a photo to a horse."""
        return can_add_to_horse(self._user)

    def __getattr__(self, key):
        if key not in FEATURES_BY_KEY:
            raise AttributeError(key)
        levels = _FeatureLevels(access_map(self._user)[key])
        setattr(self, key, levels)
        return levels


def feature_access_context(request):
    """Context processor: ``feature_access`` + ``current_role_name``."""
    user = getattr(request, 'user', None)
    if user is None:
        return {}
    return {
        'feature_access': FeatureAccess(user),
        'current_role_name': role_name_for(user),
    }


def role_name_for(user):
    """Display name of the user's role for badges (kept with access_map)."""
    return _for_current_yard(user)[1]
