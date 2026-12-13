"""Rules of a feed out that the form and the messaging bot share."""

from decimal import Decimal

from .models import FeedStock


def cost_from_stock(feed_type, unit, quantity, site):
    """The cost of ``quantity`` of a feed, from the price of the latest
    priced delivery, or None when no delivery has a price.

    The price of this site's latest delivery; another site's only when
    this one has none. Any site's (and any entry type's) newest row priced
    a Main field's bale at the Other site's price.
    """
    priced = FeedStock.objects.filter(
        feed_type=feed_type, unit=unit, entry_type=FeedStock.EntryType.DELIVERY,
        cost__gt=0, quantity__gt=0,
    ).order_by('-date', '-pk')
    latest = priced.filter(site=site).first() or priced.first()
    if latest is None:
        return None
    return (latest.cost / latest.quantity * quantity).quantize(Decimal('0.01'))
