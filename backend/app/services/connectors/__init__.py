"""Store connectors. Adding a platform means adding one module and listing it here."""

from app.services.connectors import generic, shopify, woocommerce
from app.services.connectors.base import Connector, ConnectorError, Fetcher, FetchResult

CONNECTORS: dict[str, Connector] = {
    connector.key: connector for connector in (shopify.CONNECTOR, woocommerce.CONNECTOR, generic.CONNECTOR)
}

__all__ = ["CONNECTORS", "Connector", "ConnectorError", "Fetcher", "FetchResult"]
