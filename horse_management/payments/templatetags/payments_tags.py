"""Template tags for the payments app, so that the invoice and settings
pages need no change to their views."""

from django import template

from payments import services

register = template.Library()


@register.simple_tag
def payments_enabled():
    return services.enabled()


@register.inclusion_tag('payments/_invoice_panel.html', takes_context=True)
def payment_panel(context, invoice):
    """The invoice page's "Online payment" card: the split with who has
    paid, and the payment link. Empty while payments are off."""
    # Stripe takes money for the main business only.
    if not services.enabled() or invoice.business_id:
        return {'show': False}
    from payments import split
    from payments.models import CheckoutAttempt

    account = services.current_account()
    groups = split.invoice_split(invoice)
    link = services.open_link(invoice)
    request = context.get('request')
    return {
        'show': True,
        'invoice': invoice,
        'account': account,
        'groups': [group for group in groups if group.is_shared],
        'link': link,
        'link_url': services.link_url(link, request) if link is not None else '',
        'attempts': CheckoutAttempt.objects.filter(invoice=invoice)[:5],
        'feature_access': context.get('feature_access'),
        'csrf_token': context.get('csrf_token'),
        'can_have_link': invoice.status in ('sent', 'overdue', 'paid'),
    }
