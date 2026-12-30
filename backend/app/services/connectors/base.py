"""What every store connector shares: its description, safe HTTP access and errors.

A connector turns a store's orders into one table with a row per order line.
From there the normal pipeline takes over (column mapping, cleaning, dashboard),
so a connector contains nothing about analytics.
"""

from __future__ import annotations

import ipaddress
import socket
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

import httpx
import pandas as pd

from app.core.config import Settings

# Tests replace this with an httpx.MockTransport, so no test touches the network.
TRANSPORT: httpx.BaseTransport | None = None

REDIRECTS = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 3
MAX_RATE_LIMIT_RETRIES = 4
MAX_RETRY_WAIT_SECONDS = 20


class ConnectorError(ValueError):
    """A problem the user can fix or wait out. The message is shown to them, so it never contains a secret."""


@dataclass(frozen=True)
class ConfigField:
    key: str
    label: str
    kind: str = "text"            # text, secret, select or date
    required: bool = False
    placeholder: str = ""
    help: str = ""
    options: tuple = ()           # for kind == "select": (value, label) pairs
    default: str = ""


@dataclass
class FetchResult:
    frame: pd.DataFrame
    source: str                                   # shown as the dataset's source, e.g. "Shopify · my-shop.myshopify.com"
    name: str = ""                                # suggested dataset name
    columns: dict = field(default_factory=dict)   # role -> column, when the connector knows its own layout
    status_groups: dict = field(default_factory=dict)
    currency: str | None = None
    labels: dict = field(default_factory=dict)
    detect_exclude: list = field(default_factory=list)   # columns the automatic detection should not pick
    hints: dict = field(default_factory=dict)            # role -> column, used when detection finds nothing for the role
    notes: list = field(default_factory=list)            # things the user should know about this fetch


@dataclass(frozen=True)
class Connector:
    key: str
    name: str
    description: str
    fields: tuple
    fetch: callable               # (config: dict, fetcher: Fetcher) -> FetchResult
    summary: callable             # (config: dict) -> str, safe to show (no secrets)

    def clean_config(self, config: dict) -> dict:
        """Keep known fields only, trimmed; report missing required ones."""
        cleaned, missing = {}, []
        for spec in self.fields:
            value = str(config.get(spec.key, "") or "").strip() or spec.default
            if spec.kind == "select" and value not in {option for option, _ in spec.options}:
                value = spec.default
            if spec.required and not value:
                missing.append(spec.label)
            cleaned[spec.key] = value
        if missing:
            raise ConnectorError(f"Fill in: {', '.join(missing)}.")
        return cleaned

    @property
    def secret_keys(self) -> set:
        return {spec.key for spec in self.fields if spec.kind == "secret"}


def check_url(url: str, allow_private: bool) -> str:
    """Refuse addresses the server should not be made to call.

    The address comes from a form, so without this check anyone who can reach
    the form could make the server read its own machine or its internal
    network (for example a cloud metadata service).
    """
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ConnectorError("The address must start with https:// (or http://).")
    if parts.username or parts.password:
        raise ConnectorError("Do not put a user name or password in the address; use the fields below.")
    if allow_private:
        return url
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
        addresses = {info[4][0] for info in socket.getaddrinfo(parts.hostname, port, proto=socket.IPPROTO_TCP)}
    except (socket.gaierror, UnicodeError, ValueError):
        raise ConnectorError(f"The address '{parts.hostname}' could not be found. Check the spelling.") from None
    if any(not ipaddress.ip_address(address.split("%")[0]).is_global for address in addresses):
        raise ConnectorError(
            f"'{parts.hostname}' is a local or private network address, which this server does not call by default. "
            "To connect to a site on your own network, set CONNECTOR_ALLOW_PRIVATE_HOSTS=true on the backend."
        )
    return url


class Fetcher:
    """HTTP GET with the limits every connector needs: checked addresses, timeouts, size and retry caps."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.max_bytes = settings.max_upload_mb * 1024 * 1024
        self.max_pages = settings.connector_max_pages
        self.received = 0
        self.client = httpx.Client(
            timeout=settings.connector_timeout_seconds,
            follow_redirects=False,
            transport=TRANSPORT,
            headers={"User-Agent": "ecommerce-analytics-connector", "Accept": "application/json, text/csv;q=0.9, */*;q=0.5"},
        )

    def close(self) -> None:
        self.client.close()

    def get(self, url: str, *, params: dict | None = None, headers: dict | None = None, auth: tuple | None = None) -> httpx.Response:
        host = urlsplit(url).hostname
        attempts = 0
        redirects = 0
        while True:
            check_url(url, self.settings.connector_allow_private_hosts)
            try:
                response = self.client.get(url, params=params, headers=headers, auth=auth)
            except httpx.TimeoutException:
                raise ConnectorError(f"'{host}' did not answer in {self.settings.connector_timeout_seconds:g} seconds. Try again later.") from None
            except httpx.HTTPError:
                raise ConnectorError(f"Could not connect to '{host}'. Check the address and that the site is online.") from None

            if response.status_code in REDIRECTS:
                target = urljoin(str(response.url), response.headers.get("location", ""))
                redirects += 1
                if urlsplit(target).hostname != host or redirects > MAX_REDIRECTS:
                    # Credentials are never forwarded to a different site.
                    raise ConnectorError(f"'{host}' redirects to another address ({urlsplit(target).hostname}). Enter that address directly.")
                url, params = target, None
                continue
            if response.status_code == 429 and attempts < MAX_RATE_LIMIT_RETRIES:
                attempts += 1
                time.sleep(_retry_wait(response))
                continue
            _raise_for_status(response, host)

            self.received += len(response.content)
            if self.received > self.max_bytes:
                raise ConnectorError(f"The store sent more than {self.settings.max_upload_mb} MB. Narrow the date range and try again.")
            return response


def _retry_wait(response: httpx.Response) -> float:
    try:
        return min(max(float(response.headers.get("retry-after", "2")), 0), MAX_RETRY_WAIT_SECONDS)
    except ValueError:
        return 2.0


def _raise_for_status(response: httpx.Response, host: str | None) -> None:
    code = response.status_code
    if code < 400:
        return
    if code in {401, 403}:
        raise ConnectorError(f"'{host}' refused the credentials (HTTP {code}). Check the key or token, and that it is allowed to read orders.")
    if code == 404:
        raise ConnectorError(f"Nothing was found at that address on '{host}' (HTTP 404). Check the address.")
    if code == 429:
        raise ConnectorError(f"'{host}' is limiting requests (HTTP 429). Wait a few minutes and try again.")
    if code >= 500:
        raise ConnectorError(f"'{host}' reported a server error (HTTP {code}). Try again later.")
    raise ConnectorError(f"'{host}' rejected the request (HTTP {code}).")


def next_link(response: httpx.Response) -> str | None:
    """The rel="next" address of a paginated response, if any."""
    link = response.links.get("next", {}).get("url")
    return urljoin(str(response.url), link) if link else None


def parse_json(response: httpx.Response, host: str | None):
    try:
        return response.json()
    except ValueError:
        raise ConnectorError(f"'{host}' did not answer with JSON. Check the address; it may be a web page rather than an API.") from None


def plain_timestamp(value) -> str | None:
    """'2024-03-05T14:30:00+05:30' -> '2024-03-05 14:30:00': the store's own clock time, without the offset."""
    if not value or not isinstance(value, str) or len(value) < 10:
        return None
    return value[:19].replace("T", " ")


def number(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
