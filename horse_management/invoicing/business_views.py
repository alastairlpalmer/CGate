"""The yard's other businesses, in Settings (core.BillingBusiness)."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.forms import BillingBusinessForm
from core.models import BillingBusiness, BusinessSettings
from core.permissions import feature_required

BACK = 'set-integrations'


def _settings_page():
    return redirect(f"{reverse('app_settings')}#{BACK}")


@feature_required('settings')
def business_add(request):
    main = BusinessSettings.get_settings()
    form = BillingBusinessForm(request.POST or None, initial={
        # Usually the same yard: only what is different needs typing.
        'address': main.address, 'phone': main.phone, 'email': main.email, 'website': main.website,
    })
    if request.method == 'POST' and form.is_valid():
        business = form.save()
        messages.success(
            request, f'{business} added. Now connect its Xero account, and choose it on each owner that it invoices.')
        return _settings_page()
    return render(request, 'settings/business_form.html', {'form': form, 'group': BACK})


@feature_required('settings')
def business_edit(request, pk):
    business = get_object_or_404(BillingBusiness, pk=pk)
    form = BillingBusinessForm(request.POST or None, instance=business)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{business} saved.')
        return _settings_page()
    return render(request, 'settings/business_form.html', {
        'form': form, 'object': business, 'can_remove': _can_remove(business), 'group': BACK,
    })


def _can_remove(business):
    connection = getattr(business, 'xero_connection', None)
    return not business.in_use and not (connection and connection.is_active)


@feature_required('settings')
@require_POST
def business_remove(request, pk):
    business = get_object_or_404(BillingBusiness, pk=pk)
    if not _can_remove(business):
        messages.error(
            request, f'{business} has owners, invoices or a connected Xero account, so it stays. '
            'Its invoices are part of your records.')
    else:
        business.delete()
        messages.success(request, f'{business} removed.')
    return _settings_page()
