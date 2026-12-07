from decimal import Decimal

from django import template

from staff.hours import format_hours

register = template.Library()


@register.filter
def hours(value):
    """Decimal('7.50') -> '7.5'; 0 or None -> '0'."""
    if not value:
        return '0'
    return format_hours(Decimal(value))
