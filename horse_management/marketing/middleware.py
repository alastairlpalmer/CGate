from . import search


class SearchIndexMiddleware:
    """Tell search engines what they may index (``X-Robots-Tag``).

    On a host that is not the main address (a Vercel preview, a Railway
    address): ``noindex, nofollow`` on every answer, so Google keeps one
    copy of each page. On the main host: ``noindex`` on every answer that
    is not a public page (search.indexable). The sign-in page, password
    reset and the app are not for search results.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not search.on_main_host(request):
            response['X-Robots-Tag'] = 'noindex, nofollow'
        elif not search.indexable(request, response):
            response['X-Robots-Tag'] = 'noindex'
        return response
