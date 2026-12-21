from django.db import models


class ContactMessage(models.Model):
    """A message from the public Contact page.

    Saved before the email is sent, so a message is never lost when email
    fails. The team reads them in the admin, and by email when
    MARKETING_CONTACT_EMAIL is set.
    """

    class Topic(models.TextChoices):
        OFFER = 'offer', 'Start a free trial'
        DEMO = 'demo', 'Ask for a demo'
        PRICING = 'pricing', 'A question about pricing'
        # Training and Breeding, before they are out (content.PARTNER).
        PARTNER = 'partner', 'Become a design partner'
        # The Finances & payroll service (content.OFFERS): bookkeeping,
        # payroll, VAT and tax returns, done by our team.
        FINANCES = 'finances', 'Bookkeeping, payroll and tax'
        OTHER = 'other', 'Something else'

    class FoundVia(models.TextChoices):
        # The visitor's own answer. It shows which places bring enquiries,
        # AI assistants among them (docs/AI_SEARCH_PLAN.md).
        SEARCH = 'search', 'A search engine, like Google or Bing'
        AI = 'ai', 'An AI assistant, like ChatGPT, Copilot or Gemini'
        REVIEW_SITE = 'review_site', 'A software review site, like Capterra'
        XERO = 'xero', 'Xero, or my accountant'
        PERSON = 'person', 'A person told me about it'
        SOCIAL = 'social', 'Social media'
        EVENT = 'event', 'A show or an event'
        OTHER = 'other', 'Something else'

    topic = models.CharField(max_length=20, choices=Topic.choices, default=Topic.DEMO)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    yard_name = models.CharField('yard name', max_length=160, blank=True)
    horses = models.PositiveIntegerField('number of horses', null=True, blank=True)
    message = models.TextField(max_length=4000, blank=True)
    found_via = models.CharField('how they found EquiTab', max_length=20, choices=FoundVia.choices, blank=True)
    # The quote from the Pricing page, worked out again on the server.
    quote = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    emailed_at = models.DateTimeField(null=True, blank=True)
    handled = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.get_topic_display()})'


class NewsletterSignup(models.Model):
    """An email address from the newsletter form on Home (your request of 18 December 2026).

    One row for each address: a second signup with the same address keeps
    the first row. The team reads them in the admin.
    """

    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Set when the person asks to stop getting the news.
    unsubscribed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.email
