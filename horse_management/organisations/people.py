"""The people of the current yard: its members (organisations.Membership).

Multi-tenancy wave 1, step 2. A person (``auth.User``) is not a yard row:
one person can belong to more than one yard. So the yard manager does not
filter people. Each list of people that a yard sees (Settings, Users; a
choice of staff; who is told about an event) uses ``members()``:

    members()                                    # every member
    members(User.objects.filter(is_active=True)) # with other filters

Like the yard manager (organisations/managers.py), the condition reads the
current yard when the query runs, and with no current yard
``ORGANISATION_SCOPE`` decides: every person (``warn``, ``quiet``), or
``OrganisationNotSet`` (``strict``).

Not filtered, on purpose: signing in (a person signs in before a yard is
chosen), and the check that an email address or user name is free (they
are unique on the whole platform).
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import FullResultSet
from django.db.models import F
from django.db.models.lookups import Lookup

from .context import current_organisation_id
from .managers import no_current_organisation
from .models import Membership


class MemberOfCurrentOrganisation(Lookup):
    """``WHERE <user>.id IN (the current yard's members)``."""

    lookup_name = 'member_of_current_organisation'
    prepare_rhs = False

    def __init__(self, lhs=None, rhs=None):
        super().__init__(F('pk') if lhs is None else lhs, None)

    def as_sql(self, compiler, connection):
        organisation_id = current_organisation_id()
        if organisation_id is None:
            no_current_organisation(self.lhs.target.model)
            raise FullResultSet  # no condition: every person
        lhs_sql, params = self.process_lhs(compiler, connection)
        quote = connection.ops.quote_name
        meta = Membership._meta
        user_id = quote(meta.get_field('user').column)
        organisation = quote(meta.get_field('organisation').column)
        return (
            f'{lhs_sql} IN (SELECT {user_id} FROM {quote(meta.db_table)} '
            f'WHERE {organisation} = %s)',
            (*params, organisation_id),
        )


def members(queryset=None):
    """``queryset`` (every person if None) with only the current yard's members."""
    if queryset is None:
        queryset = get_user_model().objects.all()
    return queryset.filter(MemberOfCurrentOrganisation())

