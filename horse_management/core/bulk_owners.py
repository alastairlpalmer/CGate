"""Change Owner: many horses go to one owner, from the bulk bar.

The bar sends ``action_type=owner`` to health's bulk views, which pass the
request here, as they do for training. The billing rules are those of the
Owners pop-up (``PlacementService.change_owners``): the new owner pays from
the date on the form, and the days before it stay with the owners as they
were.

The save is all or nothing. A sale of ten horses with nine of them saved is
easy to miss and puts the tenth on the wrong bill.
"""

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.utils.formats import date_format

from .forms import NewOwnerMixin, OwnerChoiceField, can_add_owners, name_list, save_new_owners
from .models import PRIMARY_SHARE_ORDER, Horse, OwnershipShare, Placement
from .permissions import LEVEL_FULL, has_feature_access
from .services import PlacementService
from .views._popup import popup_saved_response

TEMPLATE = 'horses/partials/bulk_owner_form.html'


class BulkOwnerForm(NewOwnerMixin, forms.Form):
    new_owner = OwnerChoiceField(
        label='New owner', error_messages={'required': 'Choose the new owner.'},
    )
    from_date = forms.DateField(
        label='Owner changes from',
        error_messages={'required': 'Enter the date the owner changes from.'},
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', 'x-model': 'day'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['from_date'].widget.attrs['max'] = timezone.localdate().isoformat()

    def clean_from_date(self):
        day = self.cleaned_data['from_date']
        if day > timezone.localdate():
            raise ValidationError(
                "The owner can't change from a date in the future. Record the change on the day it happens."
            )
        return day


def _ids(data, name):
    """Numeric ids, in order and de-duplicated."""
    return list(dict.fromkeys(int(i) for i in data.getlist(name) if i.isdigit()))


def _rows(horse_ids):
    """One row for each horse in the sheet: who owns it now, and the last
    day of its livery that is on an invoice."""
    horses = list(Horse.objects.filter(pk__in=horse_ids).order_by('name', 'pk'))
    pks = [horse.pk for horse in horses]
    shares, stays = {}, {}
    for share in (OwnershipShare.objects.filter(horse__in=pks)
                  .select_related('owner').order_by(*PRIMARY_SHARE_ORDER)):
        shares.setdefault(share.horse_id, []).append(share)
    for stay in Placement.objects.filter(horse__in=pks, end_date__isnull=True).select_related('owner'):
        stays[stay.horse_id] = stay
    invoiced = PlacementService.last_invoiced_livery_of(pks)
    rows = []
    for horse in horses:
        own = shares.get(horse.pk, [])
        stay = stays.get(horse.pk)
        last_day, number = invoiced.get(horse.pk, (None, ''))
        if len(own) > 1:
            owners = ', '.join(f'{s.owner.name} {s.share_percentage.normalize():f}%' for s in own)
        elif own:
            owners = own[0].owner.name
        else:
            owners = stay.owner.name if stay else 'No owner'
        rows.append({
            'horse': horse,
            'owners': owners,
            'co_owned': len(own) > 1,
            # Compared with the same text in the post: the owners that the
            # person saw when they pressed the button.
            'seen': ' '.join(sorted(f'{s.owner_id}:{s.share_percentage}' for s in own)),
            'owner_ids': {s.owner_id for s in own} | ({stay.owner_id} if stay else set()),
            'invoiced_to': last_day,
            'invoice_number': number,
        })
    return rows


def _render(request, form, rows, picked):
    for row in rows:
        row['ticked'] = row['horse'].pk in picked
    return render(request, TEMPLATE, {
        'form': form,
        'rows': rows,
        # Checkbox values are text in a browser, so the ids are text here too.
        'picked_ids': [str(row['horse'].pk) for row in rows if row['ticked']],
        'day': form['from_date'].value() or '',
        'today': timezone.localdate(),
    })


def bulk_form(request):
    if not has_feature_access(request.user, 'horses', LEVEL_FULL):
        raise PermissionDenied
    rows = _rows(_ids(request.GET, 'horse_ids'))
    form = BulkOwnerForm(
        initial={'from_date': timezone.localdate().isoformat()}, new_owners=can_add_owners(request.user),
    )
    # A horse with co-owners is not ticked: to give it to one owner takes
    # the shares of all the others away, so the person chooses that.
    return _render(request, form, rows, {row['horse'].pk for row in rows if not row['co_owned']})


def _problem(rows, owner, day, seen):
    """Why these horses cannot go to ``owner`` from ``day``, or ''."""
    if not rows:
        return 'Tick at least one horse.'
    changed = [row['horse'] for row in rows if seen(row) is not None and seen(row) != row['seen']]
    if changed:
        return (
            f"Someone changed the owners of {name_list(changed)} after you opened this. "
            "The list now shows the new owners. Check it, then save again."
        )
    invoiced = [
        row for row in rows
        if row['invoiced_to'] and day <= row['invoiced_to'] and row['owner_ids'] != {owner.pk}
    ]
    if invoiced:
        last = max(row['invoiced_to'] for row in invoiced)
        numbers = sorted({row['invoice_number'] for row in invoiced})
        return (
            f"Livery for {name_list([row['horse'] for row in invoiced])} is on an invoice up to "
            f"{date_format(last, 'j M Y')} ({', '.join(numbers[:3])}{' and more' if len(numbers) > 3 else ''}). "
            "Choose a date after that, untick these horses, or cancel the invoice first."
        )
    return ''


def bulk_apply(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')
    if not has_feature_access(request.user, 'horses', LEVEL_FULL):
        raise PermissionDenied
    rows = _rows(_ids(request.POST, 'horse_ids'))
    if not rows:
        return HttpResponseBadRequest('Invalid request')
    asked = set(_ids(request.POST, 'picked'))
    picked = [row for row in rows if row['horse'].pk in asked]
    form = BulkOwnerForm(request.POST, new_owners=can_add_owners(request.user))
    if form.is_valid():
        day = form.cleaned_data['from_date']
        problem = _problem(
            picked, form.cleaned_data['new_owner'], day,
            lambda row: request.POST.get(f"seen_{row['horse'].pk}"),
        )
        if problem:
            form.add_error(None, problem)
    if not form.is_valid():
        return _render(request, form, rows, asked)

    changed, same, horse = [], [], None
    try:
        with transaction.atomic():
            save_new_owners(form)
            owner = form.cleaned_data['new_owner']
            # In the order of the keys, so two saves at once cannot each
            # wait for a horse that the other has locked.
            for row in sorted(picked, key=lambda row: row['horse'].pk):
                horse = row['horse']
                (changed if PlacementService.give_to_owner(horse, owner, day) else same).append(horse)
    except (ValidationError, IntegrityError) as error:
        reason = (
            '; '.join(error.messages) if isinstance(error, ValidationError)
            else 'Another change was saved at the same time. Try again.'
        )
        form.add_error(None, f'{horse.name}: {reason}' if horse else reason)
        return _render(request, form, rows, asked)

    if changed:
        changed.sort(key=lambda horse: horse.name)
        count = len(changed)
        who = name_list(changed) if count <= 3 else f'{count} horses'
        messages.success(
            request,
            f"{who} now {'belongs' if count == 1 else 'belong'} to {owner.name}. "
            f"Livery from {date_format(day, 'j M Y')} is billed to {owner.name}. "
            "The days before that stay with the owners as they were.",
        )
    if same:
        messages.info(request, f"Not changed, because {owner.name} is the owner already: {name_list(same)}.")
    return popup_saved_response()
