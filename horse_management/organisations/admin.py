from django import forms
from django.contrib import admin, messages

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
        fields = ('name', 'slug', 'status', 'plan', 'data_region')

    def clean_administrator_email(self):
        from django.contrib.auth import get_user_model

        email = (self.cleaned_data.get('administrator_email') or '').strip().lower()
        if email and get_user_model().objects.filter(email__iexact=email).count() > 1:
            raise forms.ValidationError('More than one person has this email.')
        return email


@admin.register(Organisation)
class OrganisationAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'status', 'plan', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'slug')
    readonly_fields = ('created_at', 'updated_at')
    prepopulated_fields = {'slug': ('name',)}

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs['form'] = NewYardForm
        return super().get_form(request, obj, **kwargs)

    def get_fields(self, request, obj=None):
        if obj is None:
            return (
                'name', 'slug', 'status', 'plan', 'data_region',
                'administrator_email', 'administrator_first_name', 'administrator_last_name',
            )
        return super().get_fields(request, obj)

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
