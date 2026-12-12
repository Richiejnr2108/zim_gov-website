from django.conf import settings

from .base import GatewayError, InvalidSignature  # noqa: F401


def get_gateway(name=None):
    name = name or settings.PAYMENT_GATEWAY
    if name == "mock":
        if not settings.PAYMENTS_ALLOW_MOCK:
            raise GatewayError("The payment simulator is disabled on this server.")
        from .mock import MockGateway
        return MockGateway()
    if name == "cbz":
        from .cbz import CBZGateway
        return CBZGateway()
    raise GatewayError(f"Unknown payment gateway '{name}'.")
