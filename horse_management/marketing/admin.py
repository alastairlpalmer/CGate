from django.contrib import admin

from .models import ContactMessage, NewsletterSignup


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'name', 'email', 'topic', 'yard_name', 'horses', 'found_via', 'emailed_at', 'handled')
    list_filter = ('topic', 'found_via', 'handled')
    # The count next to each filter choice: how many enquiries came from AI
    # assistants, from search engines, and so on.
    show_facets = admin.ShowFacets.ALWAYS
    list_editable = ('handled',)
    search_fields = ('name', 'email', 'yard_name', 'message')
    readonly_fields = ('topic', 'name', 'email', 'phone', 'yard_name', 'horses', 'quote', 'message', 'found_via',
                       'created_at', 'emailed_at')


@admin.register(NewsletterSignup)
class NewsletterSignupAdmin(admin.ModelAdmin):
    list_display = ('email', 'created_at', 'unsubscribed_at')
    list_filter = (('unsubscribed_at', admin.EmptyFieldListFilter),)
    search_fields = ('email',)
    readonly_fields = ('email', 'created_at')
