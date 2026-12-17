"""The payment provider of the install (settings.PAYMENTS_PROVIDER)."""

from django.conf import settings

from .base import (  # noqa: F401  (the names other code uses)
    AccountStatus, BadEvent, CheckoutRequest, CheckoutSession, Event, PaymentResult, Provider, ProviderError,
)


def get_provider(name=None):
    name = name or settings.PAYMENTS_PROVIDER
    if name == 'stripe':
        from .stripe import StripeProvider
        return StripeProvider()
    if name == 'fake':
        from .fake import FakeProvider
        return FakeProvider()
    raise ValueError(f'Unknown payment provider {name!r}')
