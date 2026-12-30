"""Shopify: orders from the Admin REST API, one row per line item.

Needs the shop's myshopify.com address and an Admin API access token from a
custom app with the read_orders scope. Shopify returns only recent orders
(about 60 days) unless the app also has read_all_orders.
"""

from __future__ import annotations

import re

import pandas as pd

from app.services.connectors.base import (
    ConfigField, Connector, ConnectorError, Fetcher, FetchResult, next_link, number, parse_json, plain_timestamp,
)

SHOP = re.compile(r"^[a-z0-9][a-z0-9-]*\.myshopify\.com$")
VERSION = re.compile(r"^(\d{4}-\d{2}|unstable)$")
DEFAULT_VERSION = "2026-10"
PAGE_SIZE = 250
COLUMNS = [
    "Order ID", "Order Date", "Status", "Payment Status", "Product", "SKU", "Variant", "Vendor", "Quantity",
    "Unit Price", "Amount", "City", "Region", "Country", "Channel", "Currency",
]
STATUS_GROUPS = {
    "Fulfilled": "Shipped", "Partially fulfilled": "Pending", "Unfulfilled": "Pending", "Cancelled": "Cancelled",
}
FULFILMENT = {"fulfilled": "Fulfilled", "partial": "Partially fulfilled", "restocked": "Unfulfilled"}


def shop_domain(value: str) -> str:
    domain = re.sub(r"^https?://", "", value.strip().lower()).split("/")[0]
    if "." not in domain:
        domain += ".myshopify.com"
    if not SHOP.match(domain):
        raise ConnectorError("Enter the shop's myshopify.com address, for example my-store.myshopify.com.")
    return domain


def order_rows(order: dict) -> list[dict]:
    """One row per line item, plus one negative row per refunded line item."""
    cancelled = bool(order.get("cancelled_at"))
    address = order.get("shipping_address") or order.get("billing_address") or {}
    shared = {
        "Order ID": order.get("name") or order.get("id"),
        "Order Date": plain_timestamp(order.get("created_at")),
        "Status": "Cancelled" if cancelled else FULFILMENT.get(order.get("fulfillment_status") or "", "Unfulfilled"),
        "Payment Status": order.get("financial_status"),
        "City": address.get("city"),
        "Region": address.get("province"),
        "Country": address.get("country"),
        "Channel": order.get("source_name"),
        "Currency": order.get("currency"),
    }
    rows, by_id = [], {}
    for item in order.get("line_items") or []:
        quantity = number(item.get("quantity"))
        price = number(item.get("price"))
        # discount_allocations holds every discount that landed on this line
        # (its own and its share of order-level codes); older data has total_discount only.
        if item.get("discount_allocations") is not None:
            discount = sum(number(part.get("amount")) for part in item["discount_allocations"])
        else:
            discount = number(item.get("total_discount"))
        row = shared | {
            "Product": item.get("title") or item.get("name"),
            "SKU": item.get("sku") or None,
            "Variant": item.get("variant_title") or None,
            "Vendor": item.get("vendor") or None,
            "Quantity": quantity,
            "Unit Price": price,
            "Amount": round(price * quantity - discount, 2),
        }
        rows.append(row)
        by_id[item.get("id")] = row
    if cancelled:
        return rows       # a cancelled order is not a sale, so its refund is not a return
    for refund in order.get("refunds") or []:
        for part in refund.get("refund_line_items") or []:
            original = by_id.get(part.get("line_item_id"))
            if original is None or not number(part.get("quantity")):
                continue
            rows.append(original | {
                "Order Date": plain_timestamp(refund.get("created_at")) or original["Order Date"],
                "Quantity": -number(part.get("quantity")),
                "Amount": -abs(number(part.get("subtotal"))),
            })
    return rows


def fetch(config: dict, fetcher: Fetcher) -> FetchResult:
    shop = shop_domain(config["shop"])
    version = config.get("api_version") or DEFAULT_VERSION
    if not VERSION.match(version):
        raise ConnectorError("The API version looks like 2026-10 (year and month).")
    headers = {"X-Shopify-Access-Token": config["token"]}
    params = {"status": "any", "limit": PAGE_SIZE}
    if config.get("since"):
        params["created_at_min"] = f"{config['since']}T00:00:00"
    url = f"https://{shop}/admin/api/{version}/orders.json"

    rows, orders, test_orders = [], 0, 0
    for _ in range(fetcher.max_pages):
        response = fetcher.get(url, params=params, headers=headers)
        page = parse_json(response, shop).get("orders")
        if not isinstance(page, list):
            raise ConnectorError("Shopify answered without a list of orders. Check the API version.")
        for order in page:
            if order.get("test"):
                test_orders += 1
                continue
            orders += 1
            rows.extend(order_rows(order))
        url, params = next_link(response), None      # the next address already carries the query
        if not url:
            break
    else:
        raise ConnectorError("The shop has more orders than one fetch can hold. Set a 'since' date and try again.")

    frame = pd.DataFrame(rows, columns=COLUMNS)
    notes = [f"{orders:,} orders read from Shopify. Amounts are after discounts and before tax and shipping."]
    if test_orders:
        notes.append(f"{test_orders:,} test orders were left out.")
    currencies = frame["Currency"].dropna()
    return FetchResult(
        frame=frame,
        source=f"Shopify · {shop}",
        name=shop.split(".")[0].replace("-", " ").title(),
        columns={
            "order_id": "Order ID", "order_date": "Order Date", "status": "Status", "product": "Product", "sku": "SKU",
            "variant": "Variant", "quantity": "Quantity", "amount": "Amount", "city": "City", "region": "Region",
            "channel": "Channel",
        },
        status_groups=STATUS_GROUPS,
        currency=currencies.mode().iat[0] if len(currencies) else None,
        labels={"region": "State / province", "channel": "Sales channel", "variant": "Variant"},
        notes=notes,
    )


CONNECTOR = Connector(
    key="shopify",
    name="Shopify",
    description="Orders from a Shopify store, through a custom app's Admin API access token.",
    fields=(
        ConfigField("shop", "Shop address", required=True, placeholder="my-store.myshopify.com",
                    help="The address ending in .myshopify.com, not your public domain."),
        ConfigField("token", "Admin API access token", kind="secret", required=True, placeholder="shpat_…",
                    help="Shopify admin → Settings → Apps → Develop apps → your app → API credentials. The app needs the read_orders scope."),
        ConfigField("since", "Orders since", kind="date",
                    help="Optional. Shopify returns about the last 60 days unless the app also has read_all_orders."),
        ConfigField("api_version", "API version", default=DEFAULT_VERSION, placeholder=DEFAULT_VERSION,
                    help="Change only if Shopify has retired this version."),
    ),
    fetch=fetch,
    summary=lambda config: shop_domain(config["shop"]),
)
