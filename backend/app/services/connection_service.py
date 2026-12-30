"""Connecting a store: fetch its orders, confirm the columns once, then sync on demand or on a timer.

A fetch produces the same thing as an uploaded file (a table of order lines),
so it goes through the same two steps: inspect, then activate. When the
mapping is confirmed the connection is saved, and a sync repeats the fetch and
cleans the result with the saved mapping.

The connection file holds the store's credentials. It stays on the server,
readable by the service account only, and no endpoint ever returns it.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from app.core.config import Settings, get_settings
from app.services import dataset_service
from app.services.connectors import CONNECTORS, Connector, ConnectorError, Fetcher, FetchResult
from app.services.data_store import NoSalesError, dataset_profile, write_dataset
from src.dataset_profile import Profile

logger = logging.getLogger("ecommerce_analytics.connection")

CONNECTION_FILE = "connection.json"
AUTO_SYNC_CHOICES = (0, 15, 60, 360, 1440)       # minutes; 0 = only when asked
CHECK_EVERY_SECONDS = 30
MAX_VALUE_LENGTH = 2000

# The fetch waiting for its column mapping: upload id -> connector and settings.
_pending: dict[str, dict] = {}
_sync_lock = threading.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _path(settings: Settings) -> Path:
    return settings.processed_dir / CONNECTION_FILE


def _load(settings: Settings) -> dict | None:
    try:
        return json.loads(_path(settings).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def _save(connection: dict, settings: Settings) -> None:
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    target = _path(settings)
    handle, temporary = tempfile.mkstemp(dir=settings.processed_dir, prefix=".connection-")
    with os.fdopen(handle, "w", encoding="utf-8") as file:      # mkstemp creates the file readable by its owner only
        json.dump(connection, file, indent=2, ensure_ascii=False)
    os.replace(temporary, target)


def _forget(settings: Settings) -> None:
    _path(settings).unlink(missing_ok=True)


def _connector(key: str) -> Connector:
    if key not in CONNECTORS:
        raise ConnectorError(f"Unknown source '{key}'.")
    return CONNECTORS[key]


def connector_list() -> list[dict]:
    return [
        {
            "key": connector.key,
            "name": connector.name,
            "description": connector.description,
            "fields": [
                {
                    "key": spec.key, "label": spec.label, "kind": spec.kind, "required": spec.required,
                    "placeholder": spec.placeholder, "help": spec.help, "default": spec.default,
                    "options": [{"value": value, "label": label} for value, label in spec.options],
                }
                for spec in connector.fields
            ],
        }
        for connector in CONNECTORS.values()
    ]


def _run(connector: Connector, config: dict, settings: Settings) -> FetchResult:
    fetcher = Fetcher(settings)
    try:
        result = connector.fetch(config, fetcher)
    finally:
        fetcher.close()
    if result.frame.empty:
        raise ConnectorError("The connection works, but it returned no orders. Check the period or the address.")
    return result


def _as_a_file(frame: pd.DataFrame, path: Path) -> pd.DataFrame:
    """Write the fetched rows as CSV and read them back, so a fetch is treated exactly like an upload."""
    frame.to_csv(path, index=False)
    raw = pd.read_csv(path, low_memory=False)
    raw.columns = [str(column) for column in raw.columns]
    return raw


def fetch_preview(connector_key: str, config: dict, settings: Settings | None = None) -> dict:
    """Step 1: fetch the orders and suggest a column mapping. Nothing changes in the dashboard yet."""
    settings = settings or get_settings()
    connector = _connector(connector_key)
    if any(len(str(value)) > MAX_VALUE_LENGTH for value in config.values()):
        raise ConnectorError("One of the values is too long.")
    config = connector.clean_config(config)
    result = _run(connector, config, settings)

    upload_id, path = dataset_service.new_upload_path("orders.csv", settings)
    raw = _as_a_file(result.frame, path)
    dataset_service.remember_upload(upload_id, raw)
    payload = dataset_service.inspect_upload(upload_id, result.source, settings, exclude=result.detect_exclude)

    suggestion = payload["suggestion"]
    if result.columns:
        # The connector built these columns itself, so it knows what they are.
        columns = {role: column for role, column in result.columns.items() if column in raw.columns and raw[column].notna().any()}
        suggestion["columns"] = columns
        suggestion["labels"] = dataset_profile.default_labels(columns)
        suggestion["date_format"] = dataset_profile.detect_date_format(raw[columns["order_date"]])[0] if "order_date" in columns else None
    for role, column in result.hints.items():
        if role not in suggestion["columns"] and column in raw.columns and column not in suggestion["columns"].values():
            suggestion["columns"][role] = column
    suggestion["labels"] |= {role: label for role, label in result.labels.items() if role in suggestion["columns"]}
    suggestion["name"] = result.name or suggestion["name"]
    suggestion["source_file"] = result.source
    if result.currency in dataset_profile.CURRENCIES:
        suggestion["currency"] = result.currency
    statuses = dataset_profile.status_values(raw, suggestion["columns"].get("status"))
    for status in statuses:
        status["group"] = result.status_groups.get(status["value"], status["group"])
    suggestion["status_groups"] = {status["value"]: status["group"] for status in statuses}
    payload["status_values"] = statuses
    payload["problems"] = dataset_profile.validate_profile(raw, Profile.from_dict(suggestion))
    payload["notes"] = result.notes

    _pending.clear()
    _pending[upload_id] = {"connector": connector.key, "config": config}
    return payload


def on_dataset_activated(upload_id: str, profile: Profile, settings: Settings) -> None:
    """Called when any dataset becomes active: keep the connection if it came from a store, drop it otherwise."""
    pending = _pending.pop(upload_id, None)
    if pending is None:
        _forget(settings)          # a file was uploaded, so the dashboard no longer shows the store
        return
    _save({
        "connector": pending["connector"],
        "config": pending["config"],
        "profile": profile.to_dict(),
        "connected_at": _now(),
        "last_attempt_at": _now(),
        "last_sync_at": _now(),
        "last_sync_status": "ok",
        "last_error": None,
        "auto_sync_minutes": 0,
    }, settings)


def on_sample_restored(settings: Settings) -> None:
    _forget(settings)


def status(settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    connection = _load(settings)
    if connection is None or connection.get("connector") not in CONNECTORS:
        return {"connected": False, "syncing": False, "auto_sync_choices": list(AUTO_SYNC_CHOICES)}
    connector = CONNECTORS[connection["connector"]]
    return {
        "connected": True,
        "connector": connector.key,
        "connector_name": connector.name,
        "source": connector.summary(connection["config"]),       # address only; never a key or token
        "connected_at": connection.get("connected_at"),
        "last_sync_at": connection.get("last_sync_at"),
        "last_sync_status": connection.get("last_sync_status"),
        "last_error": connection.get("last_error"),
        "auto_sync_minutes": connection.get("auto_sync_minutes", 0),
        "auto_sync_choices": list(AUTO_SYNC_CHOICES),
        "syncing": _sync_lock.locked(),
    }


def sync(settings: Settings | None = None) -> dict:
    """Fetch the store's orders again and rebuild the dashboard's data with the saved mapping."""
    settings = settings or get_settings()
    if not _sync_lock.acquire(blocking=False):
        raise ConnectorError("A sync is already running. Wait for it to finish.")
    try:
        connection = _load(settings)
        if connection is None or connection.get("connector") not in CONNECTORS:
            raise ConnectorError("No store is connected.")
        connection["last_attempt_at"] = _now()
        try:
            profile = _rebuild(connection, settings)
        except (ConnectorError, NoSalesError) as error:
            # The previous data stays in place; only the outcome is recorded.
            connection |= {"last_sync_status": "failed", "last_error": str(error)}
            _save(connection, settings)
            raise ConnectorError(str(error)) from error
        connection |= {"profile": profile.to_dict(), "last_sync_at": _now(), "last_sync_status": "ok", "last_error": None}
        _save(connection, settings)
        return dataset_service.activated_payload()
    finally:
        _sync_lock.release()


def _rebuild(connection: dict, settings: Settings) -> Profile:
    connector = CONNECTORS[connection["connector"]]
    result = _run(connector, connector.clean_config(connection["config"]), settings)
    profile = Profile.from_dict(connection["profile"])
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=settings.uploads_dir) as scratch:
        raw = _as_a_file(result.frame, Path(scratch) / "orders.csv")
        problems = dataset_profile.validate_profile(raw, profile)
        if problems:
            raise ConnectorError("The store's data no longer fits the saved column mapping. Connect again to confirm the columns. " + " ".join(problems))
        # A status that did not exist when the mapping was confirmed gets the usual suggestion.
        for item in dataset_profile.status_values(raw, profile.columns.get("status"), limit=500):
            profile.status_groups.setdefault(item["value"], item["group"])
        dataset = Path(scratch) / "dataset"
        write_dataset(raw, profile, dataset)
        dataset_service.replace_active(dataset, settings)
    return profile


def set_auto_sync(minutes: int, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    if minutes not in AUTO_SYNC_CHOICES:
        raise ConnectorError(f"Choose one of: {', '.join(str(choice) for choice in AUTO_SYNC_CHOICES)} minutes.")
    connection = _load(settings)
    if connection is None:
        raise ConnectorError("No store is connected.")
    connection["auto_sync_minutes"] = minutes
    _save(connection, settings)
    return status(settings)


def disconnect(settings: Settings | None = None) -> dict:
    """Delete the saved credentials. The data already in the dashboard stays."""
    settings = settings or get_settings()
    _forget(settings)
    _pending.clear()
    return status(settings)


# ------------------------------------------------------------------ automatic sync

def sync_is_due(connection: dict | None, now: datetime) -> bool:
    if not connection or not connection.get("auto_sync_minutes"):
        return False
    last = connection.get("last_attempt_at") or connection.get("last_sync_at")
    if not last:
        return True
    return (now - datetime.fromisoformat(last)).total_seconds() >= connection["auto_sync_minutes"] * 60


def _auto_sync_loop(stop: threading.Event) -> None:
    while not stop.wait(CHECK_EVERY_SECONDS):
        try:
            settings = get_settings()
            if sync_is_due(_load(settings), datetime.now(timezone.utc)):
                sync(settings)
                logger.info("Automatic sync finished")
        except ConnectorError as error:
            logger.warning("Automatic sync failed: %s", error)
        except Exception:  # noqa: BLE001 - the timer must survive anything
            logger.exception("Automatic sync crashed")


def start_auto_sync() -> threading.Event:
    stop = threading.Event()
    threading.Thread(target=_auto_sync_loop, args=(stop,), name="auto-sync", daemon=True).start()
    return stop
