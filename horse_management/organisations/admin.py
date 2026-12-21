from django import forms
from django.contrib import admin, messages
from django.template.loader import render_to_string
from simple_history.admin import SimpleHistoryAdmin

from .models import Membership, Organisation


class NewYardForm(forms.ModelForm):
    """Organisations, Add: the yard and its first Administrator."""

    administrator_email = forms.EmailField(
        required=False,
        help_text="The yard's first Administrator. A new person gets an email "
                  "to set a password. A person of another yard keeps their sign-in.",
    )
    administrator_first_name = forms.CharField(required=False, max_length=150)
    administrator_last_name = forms.CharField(required=False, max_length=150)

    class Meta:
        model = Organisation
        fields = ('name', 'slug', 'status', 'plan', 'data_region', 'racing_enabled', 'training_enabled')

    def clean_administrator_email(self):
        from django.contrib.auth import get_user_model

        email = (self.cleaned_data.get('administrator_email') or '').strip().lower()
        if email and get_user_model().objects.filter(email__iexact=email).count() > 1:
            raise forms.ValidationError('More than one person has this email.')
        return email


def _numbers_column(numbers, key, title):
    """A column of the list of yards, from ``overview.numbers()``."""
    def column(obj):
        value = numbers[obj.pk][key]
        if key == 'last_sign_in':
            from django.utils.formats import date_format
            from django.utils.timezone import localtime

            return date_format(localtime(value), 'j M Y') if value else 'Never'
        return value
    column.short_description = title
    return column


@admin.register(Organisation)
class OrganisationAdmin(SimpleHistoryAdmin):
    """The yards of the platform: track and manage each one.

    Platform staff only (an active superuser). The list shows a few numbers
    for each yard; a yard's page shows its overview (organisations/
    overview.py), with a link to support login. Status: trial and active
    yards work; a suspended or closed yard's people see the "paused" page
    (organisations/middleware.py). The status history keeps who changed it.

    Modules (organisations/modules.py): only platform staff switch one on or
    off for a yard, here. A new yard starts with racing and Training off. The history
    keeps who changed a module, and when.
    """

    list_display = ('name', 'status', 'plan', 'created_at')
    list_filter = ('status', 'plan', 'is_demo', 'racing_enabled', 'training_enabled')
    search_fields = ('name', 'slug')
    # is_demo stops the yard's email to its owners, vets and farriers: set
    # by create_sample_yard and ``setup_review_login --mark-demo`` only, so
    # that a click cannot set it on a real yard.
    readonly_fields = ('overview', 'is_demo', 'created_at', 'updated_at')
    prepopulated_fields = {'slug': ('name',)}
    actions = ('make_active', 'suspend', 'send_invitations_again')
    # A racing change shows in the history's Changes column ("Racing: False → True").
    history_list_display = ('status', 'plan')

    # Platform staff only: a yard's Administrator with is_staff does not
    # see the other yards.
    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False  # a yard that leaves is closed (status), not deleted

    def get_list_display(self, request):
        from .overview import RECENT_DAYS, numbers

        found = numbers()
        return (
            'name', 'status', 'plan', 'is_demo', 'racing_enabled', 'training_enabled',
            _numbers_column(found, 'people', 'People'),
            _numbers_column(found, 'recent_sign_ins', f'Signed in, {RECENT_DAYS} days'),
            _numbers_column(found, 'last_sign_in', 'Last sign-in'),
            _numbers_column(found, 'horses', 'Horses'),
            _numbers_column(found, 'owners', 'Owners'),
            _numbers_column(found, 'recent_invoices', f'Invoices, {RECENT_DAYS} days'),
            'created_at',
        )

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs['form'] = NewYardForm
        return super().get_form(request, obj, **kwargs)

    def get_fields(self, request, obj=None):
        if obj is None:
            return (
                'name', 'slug', 'status', 'plan', 'data_region', 'racing_enabled', 'training_enabled',
                'administrator_email', 'administrator_first_name', 'administrator_last_name',
            )
        return (
            'overview', 'name', 'slug', 'status', 'plan', 'data_region', 'is_demo',
            'racing_enabled', 'training_enabled', 'created_at', 'updated_at',
        )

    @admin.display(description='Overview')
    def overview(self, obj):
        from .overview import yard_overview

        if obj is None or obj.pk is None:
            return ''
        return render_to_string('admin/organisations/overview.html', yard_overview(obj))

    def _set_status(self, request, queryset, status, message):
        changed = 0
        for yard in queryset:
            if yard.status != status:
                yard.status = status
                yard.save(update_fields=['status', 'updated_at'])  # the history keeps who and when
                changed += 1
        self.message_user(request, message.format(count=changed), messages.SUCCESS)

    @admin.action(description='Make active (the yard pays)')
    def make_active(self, request, queryset):
        self._set_status(
            request, queryset, Organisation.Status.ACTIVE,
            '{count} yard(s) made active. Their people can use EquiTab.',
        )

    @admin.action(description='Suspend (its people see the "paused" page)')
    def suspend(self, request, queryset):
        self._set_status(
            request, queryset, Organisation.Status.SUSPENDED,
            '{count} yard(s) suspended. Their people see the "paused" page. Their data is kept.',
        )

    @admin.action(description='Send the invitation again (people who have not signed in)')
    def send_invitations_again(self, request, queryset):
        from core.views.account import send_invite

        sent, failed = 0, []
        for membership in (
            Membership.objects.filter(
                organisation__in=queryset, user__is_active=True, user__last_login__isnull=True,
            )
            .exclude(user__email='')
            .select_related('user')
        ):
            try:
                send_invite(request, membership.user)
            except Exception:  # noqa: BLE001 - one failed email does not stop the others
                failed.append(membership.user.email)
            else:
                sent += 1
        self.message_user(request, f'{sent} invitation(s) sent again.', messages.SUCCESS)
        if failed:
            self.message_user(request, f'Not sent: {", ".join(failed)}.', messages.WARNING)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change:
            return
        # A new yard: its starting roles, service items and work types, and
        # its first Administrator (organisations/new_yard.py).
        from .new_yard import invite_link, set_up_yard

        person, made = set_up_yard(
            obj,
            administrator_email=form.cleaned_data.get('administrator_email', ''),
            first_name=form.cleaned_data.get('administrator_first_name', ''),
            last_name=form.cleaned_data.get('administrator_last_name', ''),
        )
        if person is None:
            messages.warning(request, f'{obj.name} has no Administrator yet.')
        elif made:
            from core.views.account import send_invite

            try:
                send_invite(request, person)
            except Exception:  # noqa: BLE001 - the yard is made; the link is shown instead
                messages.warning(
                    request,
                    f'The invitation email to {person.email} was not sent. '
                    f'Send them this link to set a password: {invite_link(person)}',
                )
            else:
                messages.success(request, f'{person.email} is its Administrator. An invitation email was sent.')
        else:
            messages.success(request, f'{person.email} already had a sign-in: they are now its Administrator too.')


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    """Read only: a role is given in Settings, Users (organisations/roles.py)."""

    list_display = ('user', 'organisation', 'role', 'created_at')
    list_filter = ('organisation',)
    list_select_related = ('user', 'organisation', 'role')
    search_fields = ('user__username', 'user__email', 'organisation__name')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
