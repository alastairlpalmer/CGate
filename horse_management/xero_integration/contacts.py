"""Which owner a Xero contact is.

A yard writes "Mr Sam Carter" here and "Sam Carter" in Xero. The exact
name missed those, so nothing they paid in Xero came in, and a push made a
second contact. Two names are the same person when they differ only in
capitals, spaces, word order ("Carter, Sam") or a title that one of them
does not have. "Mr J Carter" and "Mrs J Carter" are two people.

Staff can also choose the contact on the owner's page, for a name that is
really different (a company, a maiden name).
"""

from core.models import Owner
from core.yardman_import import TITLES, owner_key, owner_name

from .models import XeroContactMapping


def _title(name):
    first = owner_name(name).lower().split(' ')[0].rstrip('.')
    return first if first in TITLES else ''


def same_name(a, b) -> bool:
    key = owner_key(a)
    return bool(key) and key == owner_key(b) and (_title(a) == _title(b) or not (_title(a) and _title(b)))


def pick(name, contacts) -> list:
    """The ``contacts`` that are ``name``, the exact name first. Only that
    one when the others can be two people (Mr and Mrs)."""
    exact = [c for c in contacts if (c.get('Name') or '').strip().lower() == name.strip().lower()]
    others = [c for c in contacts if c not in exact and same_name(name, c.get('Name') or '')]
    if len({_title(c['Name']) for c in others} - {''}) > 1:
        others = []
    return exact + others


class Owners:
    """The owner of each contact in one Xero account. Reads the owners once,
    for a list of many contacts."""

    def __init__(self, conn):
        self.conn = conn
        links = XeroContactMapping.objects.filter(
            xero_tenant_id__in=conn.tenant_ids).select_related('owner')
        self.linked = {link.xero_contact_id: link.owner for link in links}
        self.has_link = {owner.pk for owner in self.linked.values()}
        self.by_key = {}
        for owner in Owner.objects.all():
            self.by_key.setdefault(owner_key(owner.name), []).append(owner)

    def find(self, contact):
        """Linked before, or the only owner with the same name. The first
        contact with the name is linked, so that a push uses it too."""
        contact_id, name = contact.get('ContactID'), (contact.get('Name') or '').strip()
        if not contact_id:
            return None
        if contact_id in self.linked:
            return self.linked[contact_id]
        same = [o for o in self.by_key.get(owner_key(name), []) if same_name(o.name, name)]
        exact = [o for o in same if o.name.strip().lower() == name.lower()]
        found = exact or same
        if not name or len(found) != 1:
            return None
        owner = found[0]
        if owner.pk not in self.has_link:
            XeroContactMapping.objects.create(
                owner=owner, xero_contact_id=contact_id, xero_contact_name=name,
                xero_tenant_id=self.conn.xero_tenant_id,
            )
            self.has_link.add(owner.pk)
            self.linked[contact_id] = owner
        return owner

    def contacts_of(self, owner, client) -> dict:
        """``{ContactID: name}`` for one owner: the linked one, and any other
        with the same name (a push can have made a second)."""
        found = {
            link.xero_contact_id: link.xero_contact_name for link in XeroContactMapping.objects.filter(
                owner=owner, xero_tenant_id__in=self.conn.tenant_ids)
        }
        for contact in client.contacts_named(owner.name):
            if self.find(contact) == owner:
                found.setdefault(contact['ContactID'], contact.get('Name') or '')
        return found


def link(owner, contact, conn) -> str:
    """Staff say that ``contact`` is this owner. Returns why not, or ''."""
    other = XeroContactMapping.objects.filter(
        xero_contact_id=contact['ContactID']).exclude(owner=owner).select_related('owner').first()
    if other:
        return f"{contact['Name']} in Xero is linked to {other.owner.name}."
    XeroContactMapping.objects.filter(owner=owner, xero_tenant_id__in=conn.tenant_ids).delete()
    XeroContactMapping.objects.create(
        owner=owner, xero_contact_id=contact['ContactID'], xero_contact_name=contact['Name'],
        xero_tenant_id=conn.xero_tenant_id,
    )
    conn.name_matched(contact['Name'])
    return ''
