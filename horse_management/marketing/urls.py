"""The public pages (docs: "C-gate marketing site: plan and build brief").

The Home page has no URL here: it is ``/``, and ``marketing.views.root``
picks Home or the dashboard (core/urls.py).
"""

from django.urls import path, re_path

from . import content, views

app_name = 'marketing'

urlpatterns = [
    path('features/', views.features, name='features'),
    path('features/<slug:area>/', views.feature, name='feature'),
    # Pages made for one search each (content.TOPIC_PAGES).
    *[path(f'{slug}/', views.topic, {'slug': slug}, name=f'topic-{slug}') for slug in content.TOPIC_PAGES],
    path('pricing/', views.pricing, name='pricing'),
    path('about/', views.about, name='about'),
    path('your-data/', views.your_data, name='your_data'),
    # Some of the app's guides, for visitors (content.HELP_CENTRE).
    path('help-centre/', views.help_index, name='help_centre'),
    path('help-centre/<slug:slug>/', views.help_guide, name='help_guide'),
    path('contact/', views.contact, name='contact'),
    path('newsletter/', views.newsletter, name='newsletter'),
    # For search engines (marketing/search.py).
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('sitemap.xml', views.sitemap_xml, name='sitemap_xml'),
    re_path(r'^(?P<key>[A-Za-z0-9-]{8,128})\.txt$', views.indexnow_key, name='indexnow_key'),
]
