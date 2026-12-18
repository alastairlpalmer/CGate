"""What search engines may see (docs/MARKETING_SITE_PLAN.md, section 3).

One main address: ``SITE_URL`` (https://c-gate.app in production). The
same app also answers on Vercel previews and Railway addresses. Without
one main address, Google can index the same page on each host. So the
canonical address names SITE_URL, and every other host gets
``X-Robots-Tag: noindex, nofollow`` (middleware.SearchIndexMiddleware).

On the main host, only the public pages may be indexed. Every other
answer (sign-in, password reset, the app) gets ``noindex``.
"""

from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import DisallowedHost
from django.http.request import split_domain_port

from . import content

# The pages in the sitemap. robots.txt (views.robots_txt) allows the same
# paths. Home is "/": the same address is the dashboard for a signed-in
# user, so the root view marks the Home answer (mark_indexable) and the
# path alone is not enough. The old feature pages (/features/yard/ and so
# on) go to /features/ for good, so they are not in it.
PUBLIC_PATHS = ('/', '/features/',
                *(f'/{slug}/' for slug in content.TOPIC_PAGES), '/pricing/', '/about/', '/your-data/',
                '/help-centre/', *(f'/help-centre/{slug}/' for slug in content.HELP_CENTRE['guides']),
                '/contact/', '/privacy/')
INDEXABLE_PATHS = frozenset(PUBLIC_PATHS[1:] + ('/robots.txt', '/sitemap.xml'))


def _robots_allow():
    """The ``Allow`` paths of robots.txt: every public page but Home, made
    from PUBLIC_PATHS so that no page is left out (/your-data/ was, until
    14 December 2026). A rule is a start of a path, so /features/ and
    /help-centre/ cover the pages under them."""
    rules = []
    for path in ('/features/', *PUBLIC_PATHS[1:]):
        if not any(path.startswith(rule) for rule in rules):
            rules.append(path)
    return tuple(rules)


ROBOTS_ALLOW = _robots_allow()

# AI crawlers and AI tools that fetch a page for a person, named in
# robots.txt with the same rules as "*". A crawler obeys only the most
# specific group that names it, so these names go in the "*" group.
# Without a name, some AI tools (Gemini: URL_FETCH_STATUS_GOOGLE_EXTENDED_OPT_OUT)
# take the site as closed to them (18 December 2026).
AI_CRAWLERS = (
    'Google-Extended', 'GoogleOther',  # Gemini
    'GPTBot', 'ChatGPT-User', 'OAI-SearchBot',  # OpenAI
    'ClaudeBot', 'Claude-User', 'Claude-SearchBot', 'anthropic-ai',  # Anthropic
    'PerplexityBot', 'Perplexity-User',
    'Applebot', 'Applebot-Extended',
    'bingbot', 'DuckAssistBot', 'Amazonbot', 'meta-externalagent',
    'MistralAI-User', 'cohere-ai', 'CCBot',
)


def main_url():
    """SITE_URL without a trailing slash, or '' when it is not set."""
    return (getattr(settings, 'SITE_URL', '') or '').strip().rstrip('/')


def base_url(request):
    """The main address. With no SITE_URL (a local run), this request's host."""
    return main_url() or f'{request.scheme}://{request.get_host()}'


def absolute_url(request, path):
    """``path`` on the main address. A URL that is already absolute is kept."""
    if path.startswith(('http://', 'https://')):
        return path
    return base_url(request) + path


def on_main_host(request):
    """True unless SITE_URL is set and this request came to another host.
    Never on a staging copy (core/staging.py): search engines keep out,
    and it sends no usage events."""
    if getattr(settings, 'STAGING', False):
        return False
    url = main_url()
    if not url:
        return True
    try:
        host = request.get_host()
    except DisallowedHost:
        return False
    return split_domain_port(host)[0] == (urlsplit(url).hostname or '')


def mark_indexable(response):
    """Let search engines index this answer (read by SearchIndexMiddleware)."""
    response.search_indexable = True
    return response


def indexable(request, response):
    """True for a public page on a site that is on. Static files count too:
    robots.txt allows them, and a share picture must not be hidden."""
    from .views import site_enabled  # Here: views imports this module.

    if not site_enabled():
        return False
    if getattr(response, 'search_indexable', False):
        return True
    path = request.path_info
    return path in INDEXABLE_PATHS or path.startswith(settings.STATIC_URL)
