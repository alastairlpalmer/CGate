"""The host of an address that a person gives.

Use this before the server opens such an address. It accepts a plain
address only, so the host that is checked is the host that is opened.
"""

import re
from urllib.parse import urlsplit

_NOT_PLAIN = re.compile(r'[\s\\\x00-\x1f\x7f]')
_HOST = re.compile(r'([a-z0-9.-]+)(?::443)?')


def plain_host(url, schemes=('https',)) -> str:
    """The host of ``url`` in small letters, or '' when the address is not
    plain: another scheme, a user name, a port, or unusual characters."""
    url = str(url or '')
    if _NOT_PLAIN.search(url):
        return ''
    try:
        parts = urlsplit(url)
    except ValueError:
        return ''
    host = _HOST.fullmatch(parts.netloc.lower())
    return host.group(1) if host and parts.scheme in schemes else ''
