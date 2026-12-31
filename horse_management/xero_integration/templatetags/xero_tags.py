from django import template

register = template.Library()


@register.simple_tag
def xero_is_connected():
    """Returns True if a Xero account of the yard is connected and active."""
    try:
        from xero_integration.models import XeroConnection
        return bool(XeroConnection.connected())
    except Exception:
        return False


@register.simple_tag
def xero_accounts(invoice=None):
    """The Xero accounts to choose from in "Push to Xero", or [] when there
    is no choice: one account, and it is the invoice's own.

    With ``invoice``: its own account is first.
    """
    from core.models import BillingBusiness, BusinessSettings
    from xero_integration.models import XeroConnection

    if not BillingBusiness.objects.exists():
        return []
    main = BusinessSettings.get_settings()
    accounts = [
        {
            'value': conn.business_id or 'main',
            'name': (conn.business or main).business_name,
            'tenant': conn.xero_tenant_name,
            'own': invoice is not None and conn.business_id == invoice.business_id,
        }
        for conn in XeroConnection.connected()
    ]
    if invoice is None:
        return accounts if len(accounts) > 1 else []
    if len(accounts) == 1 and accounts[0]['own']:
        return []
    return sorted(accounts, key=lambda account: not account['own'])
