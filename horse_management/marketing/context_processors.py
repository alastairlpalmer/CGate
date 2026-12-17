from .views import site_enabled


def marketing(request):
    """``marketing_site``: True when the public pages are on (the sign-in page links back to Home).
    ``footer_guides``: the search pages and guides, for the footer of the public pages.
    ``equitab``: EquiTab's name and the words that say it is EquiTab's (content.EQUITAB)."""
    from .content import EQUITAB, TOPIC_PAGES

    return {'marketing_site': site_enabled(),
            'footer_guides': [{'slug': slug, 'heading': page['heading']} for slug, page in TOPIC_PAGES.items()],
            'equitab': EQUITAB}
