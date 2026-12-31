"""The filters of the owner list: the chips over the table and the Filter
menu in the bar of the table (December 2026).

Each group is one key in the address (``?balance=overdue&horses=yes``), so
filters from different groups work together, and a link keeps them. The two
chips are shortcuts into the same groups: "Owed to you" is
``balance=owed`` and "Need fixing" is ``contact=fix``.
"""

from dataclasses import dataclass

from django.db.models import Exists, OuterRef, Q

from .models import BillingBusiness, Location, OwnershipShare

ANY = ''


@dataclass
class Group:
    key: str
    label: str
    options: list  # [(value, label)], without "Any"
    select: bool = False  # a list that can be long: a drop-down, not buttons
    value: str = ANY

    @property
    def value_label(self):
        return dict(self.options).get(self.value, '')


# (key of the group, value, label of the chip)
CHIPS = (('balance', 'owed', 'Owed to you'), ('contact', 'fix', 'Need fixing'))

# ``?show=`` is the address of the chips before the menu. The dashboard and
# saved links use it. The four keys after the first two are older still.
OLD_SHOW = {
    'owed': ('balance', 'owed'), 'owes': ('balance', 'owed'), 'overdue': ('balance', 'owed'),
    'fix': ('contact', 'fix'), 'bounced': ('contact', 'fix'), 'no-email': ('contact', 'fix'),
}

# Every key that a filter can have in the address.
PARAMS = ('show', 'balance', 'horses', 'contact', 'site', 'business')


def groups_for(params, shows_money):
    """The groups that this person can use, each with its value from the
    address. A value that is not an option counts as "Any"."""
    groups = []
    if shows_money:
        groups.append(Group('balance', 'Balance', [
            ('owed', 'Owed to you'), ('overdue', 'Overdue'), ('clear', 'Nothing owed')]))
    groups += [
        Group('horses', 'Horses', [('yes', 'With horses'), ('no', 'No horses')]),
        Group('contact', 'Contact details', [('fix', 'Email needs fixing'), ('no-phone', 'No phone')]),
    ]
    sites = list(Location.objects.exclude(site='').order_by('site').values_list('site', flat=True).distinct())
    if len(sites) > 1:
        groups.append(Group('site', 'Horses at', [(site, site) for site in sites], select=True))
    if shows_money:
        from invoicing import businesses
        others = businesses.others()
        if others:
            groups.append(Group('business', 'Invoice from', [
                (businesses.MAIN, businesses.name_of(None)), *((str(b.pk), str(b)) for b in others)], select=True))

    old_key, old_value = OLD_SHOW.get(params.get('show', ''), ('', ANY))
    for group in groups:
        value = params.get(group.key, '') or (old_value if group.key == old_key else ANY)
        if value in dict(group.options):
            group.value = value
    return groups


def apply(queryset, groups):
    """``queryset`` has ``horse_count``, and ``balance`` and ``has_overdue``
    when the person may see money."""
    chosen = {group.key: group.value for group in groups if group.value}

    balance = chosen.get('balance')
    if balance == 'owed':
        queryset = queryset.filter(balance__gt=0)
    elif balance == 'overdue':
        queryset = queryset.filter(has_overdue=True)
    elif balance == 'clear':
        queryset = queryset.filter(balance=0)

    horses = chosen.get('horses')
    if horses == 'yes':
        queryset = queryset.filter(horse_count__gt=0)
    elif horses == 'no':
        queryset = queryset.filter(horse_count=0)

    contact = chosen.get('contact')
    if contact == 'fix':
        queryset = queryset.filter(
            Q(email_bounced_at__isnull=False) | Q(email='', invoice_email='', updates_email=''))
    elif contact == 'no-phone':
        queryset = queryset.filter(phone='')

    if 'site' in chosen:
        # A horse that counts in the Horses column, and is at this site now.
        queryset = queryset.filter(Exists(OwnershipShare.objects.filter(
            owner=OuterRef('pk'), horse__is_active=True,
            horse__placements__end_date__isnull=True,
            horse__placements__location__site=chosen['site'],
        )))

    if 'business' in chosen:
        from invoicing import businesses
        try:
            queryset = queryset.filter(business=businesses.from_choice(chosen['business']))
        except BillingBusiness.DoesNotExist:
            queryset = queryset.none()
    return queryset
