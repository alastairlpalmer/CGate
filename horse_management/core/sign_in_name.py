"""What a person can type to say who they are at sign-in.

An account can have three names: its email address, its username (older
accounts) and a mobile number (``UserProfile.sign_in_phone``). The password
is the same for all of them.

The sign-in backend and the lockout count (``core.axes_username``) both use
``accounts_named``, so the two cannot disagree about whose account a name is.
"""

from __future__ import annotations

import re

from django.contrib.auth import get_user_model
from django.db.models import Q

_LOOKS_LIKE_A_NUMBER = re.compile(r'\+?[0-9 ().\-]+', re.ASCII)


def mobile_number(typed) -> str:
    """``typed`` as +447700900123, or '' when it is not a mobile number.

    A number without a country code is a UK mobile (07…). A number of
    another country must start with + or 00.
    """
    text = re.sub(r'\s+', ' ', str(typed or '')).strip()
    if not _LOOKS_LIKE_A_NUMBER.fullmatch(text):
        return ''
    digits = re.sub(r'[^0-9]', '', text.replace('(0)', ''))
    if text.startswith('+'):
        pass
    elif digits.startswith('00'):
        digits = digits[2:]
    elif digits.startswith('07'):
        digits = '44' + digits[1:]
    else:
        return ''
    if digits.startswith('44'):
        digits = '44' + digits[2:].lstrip('0')
        return f'+{digits}' if re.fullmatch(r'447[0-9]{9}', digits) else ''
    return f'+{digits}' if re.fullmatch(r'[1-9][0-9]{7,14}', digits) else ''


def accounts_named(typed) -> list:
    """The accounts that ``typed`` can mean: one, or none, or an
    ambiguous few, which a sign-in must refuse.

    A username or an email address comes before a mobile number. When the
    name is one account's username and another's email address, the owner of
    the username wins.
    """
    typed = str(typed or '').strip()
    if not typed:
        return []
    accounts = get_user_model()._default_manager
    # No LIMIT: with three or more matches an unordered LIMIT 2 could omit
    # the owner of the username.
    users = list(accounts.filter(Q(username__iexact=typed) | Q(email__iexact=typed)))
    if len(users) > 1:
        owners = [user for user in users if user.username.lower() == typed.lower()]
        return owners or users
    if users:
        return users
    number = mobile_number(typed)
    return list(accounts.filter(profile__sign_in_phone=number)) if number else []


def number_is_taken(number, user=None) -> bool:
    """True when ``number`` signs in a person other than ``user``."""
    from .models import UserProfile

    taken = UserProfile.objects.filter(sign_in_phone=number)
    if user is not None and user.pk:
        taken = taken.exclude(user=user)
    return taken.exists()
