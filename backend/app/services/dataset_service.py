"""Uploading a new sales file and making it the active dataset.

Two steps, so nothing is replaced until the mapping has been confirmed:
    1. inspect   the file is saved, read, and a column mapping is suggested
    2. activate  the confirmed mapping is validated, the file is cleaned, and
                 the result replaces the active dataset
"""

from __future__ import annotations

import re
import shutil
import tempfile
import threading
import uuid
from pathlib import Path

import pandas as pd

from app.core.config import Settings, get_settings
from app.services import analytics_service
from app.services.data_store import (
    DATASET_FILES, NoSalesError, copy_dataset, data_loading, dataset_profile, has_dataset, reload_store, write_dataset,
)
from src.dataset_profile import Profile

UPLOAD_ID = re.compile(r"^[0-9a-f]{32}$")
SAMPLE_VALUES = 3
MAX_SAMPLE_LENGTH = 40

# The most recently read upload, so "activate" does not parse the file again.
_last_upload: tuple[str, pd.DataFrame] | None = None
_lock = threading.Lock()


class DatasetError(ValueError):
    """A problem with the uploaded file or its mapping that the user can fix."""

    def __init__(self, problems: list[str] | str):
        self.problems = [problems] if isinstance(problems, str) else problems
        super().__init__(" ".join(self.problems))


def allowed_extension(filename: str) -> str:
    extension = Path(filename or "").suffix.lower()
    if extension not in data_loading.READERS:
        raise DatasetError(f"Unsupported file type '{extension or filename}'. Upload a CSV or Excel file.")
    return extension


def new_upload_path(filename: str, settings: Settings | None = None) -> tuple[str, Path]:
    """A fresh server-side path for an upload. The client's file name is never used as a path."""
    settings = settings or get_settings()
    extension = allowed_extension(filename)
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    # Only the newest upload is kept.
    for old in settings.uploads_dir.iterdir():
        if old.is_file():
            old.unlink()
    upload_id = uuid.uuid4().hex
    return upload_id, settings.uploads_dir / f"{upload_id}{extension}"


def _find_upload(upload_id: str, settings: Settings) -> Path:
    if not UPLOAD_ID.match(upload_id):
        raise DatasetError("Unknown upload. Upload the file again.")
    matches = list(settings.uploads_dir.glob(f"{upload_id}.*")) if settings.uploads_dir.exists() else []
    if not matches:
        raise DatasetError("The uploaded file is no longer available. Upload it again.")
    return matches[0]


def _read_upload(upload_id: str, settings: Settings) -> pd.DataFrame:
    global _last_upload
    with _lock:
        if _last_upload and _last_upload[0] == upload_id:
            return _last_upload[1]
    path = _find_upload(upload_id, settings)
    try:
        raw = data_loading.read_table(path)
    except Exception as error:  # noqa: BLE001 - any parser failure is reported to the user
        raise DatasetError(f"The file could not be read: {error}") from error
    if raw.empty or len(raw.columns) < 2:
        raise DatasetError("The file has no rows, or only one column. Check that it is a table of orders.")
    raw.columns = [str(column) for column in raw.columns]
    with _lock:
        _last_upload = (upload_id, raw)
    return raw


def remember_upload(upload_id: str, raw: pd.DataFrame) -> None:
    """Register rows that were fetched rather than uploaded, under their upload id."""
    global _last_upload
    with _lock:
        _last_upload = (upload_id, raw)


def _column_info(raw: pd.DataFrame) -> list[dict]:
    info = []
    for name in raw.columns:
        values = raw[name].dropna()
        samples = [str(value)[:MAX_SAMPLE_LENGTH] for value in values.drop_duplicates().head(SAMPLE_VALUES)]
        info.append({
            "name": name,
            "filled_pct": float(len(values) / len(raw) * 100),
            "distinct": int(values.nunique()),
            "samples": samples,
        })
    return info


def inspect_upload(upload_id: str, filename: str, settings: Settings | None = None, exclude: list[str] | None = None) -> dict:
    """Describe the columns and suggest a mapping. `exclude` lists columns the suggestion must not use."""
    settings = settings or get_settings()
    raw = _read_upload(upload_id, settings)
    suggestion = dataset_profile.suggest_profile(raw.drop(columns=exclude or [], errors="ignore"), filename)
    return {
        "upload_id": upload_id,
        "filename": filename,
        "rows": len(raw),
        "columns": _column_info(raw),
        "roles": [
            {"key": spec.key, "label": spec.label, "description": spec.description, "kind": spec.kind}
            for spec in dataset_profile.FIELDS
        ],
        "status_group_options": dataset_profile.STATUS_GROUP_ORDER,
        "currency_options": list(dataset_profile.CURRENCIES),
        "date_format_options": dataset_profile.DATE_FORMATS,
        "suggestion": suggestion.to_dict(),
        "status_values": dataset_profile.status_values(raw, suggestion.columns.get("status")),
        "problems": dataset_profile.validate_profile(raw, suggestion),
        "notes": [],
    }


def status_values(upload_id: str, column: str, settings: Settings | None = None) -> dict:
    """Distinct values of a column, for when the user picks a different status column."""
    raw = _read_upload(upload_id, settings or get_settings())
    if column not in raw.columns:
        raise DatasetError(f"Column '{column}' is not in the file.")
    return {"status_values": dataset_profile.status_values(raw, column)}


def activated_payload() -> dict:
    store = reload_store()
    meta = analytics_service.meta(store)
    return {
        "status": "activated",
        "dataset": meta["dataset"],
        "sales_rows": meta["sales_rows"],
        "returns_rows": meta["returns_rows"],
        "cancelled_rows": meta["cancelled_rows"],
        "data_quality": meta["data_quality"],
    }


def replace_active(new_folder: Path, settings: Settings) -> None:
    """Swap the active dataset for a complete new one; a failed build never gets this far."""
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    for name in DATASET_FILES:
        shutil.move(str(new_folder / name), str(settings.processed_dir / name))


def _forget_upload(upload_id: str, settings: Settings) -> None:
    """The raw file is no longer needed once its cleaned rows are the active dataset."""
    global _last_upload
    with _lock:
        if _last_upload and _last_upload[0] == upload_id:
            _last_upload = None
    for path in settings.uploads_dir.glob(f"{upload_id}.*"):
        path.unlink(missing_ok=True)


def activate_upload(upload_id: str, profile_data: dict, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    raw = _read_upload(upload_id, settings)
    profile = Profile.from_dict(profile_data)
    profile.columns = {key: column for key, column in profile.columns.items() if column}
    profile.labels = {key: label.strip() for key, label in profile.labels.items() if label and label.strip()}
    profile.name = profile.name.strip() or "Uploaded dataset"

    problems = dataset_profile.validate_profile(raw, profile)
    if problems:
        raise DatasetError(problems)

    with tempfile.TemporaryDirectory(dir=settings.uploads_dir) as scratch:
        try:
            write_dataset(raw, profile, Path(scratch))
        except NoSalesError as error:
            raise DatasetError(str(error)) from error
        replace_active(Path(scratch), settings)
    _forget_upload(upload_id, settings)
    # Imported here because the connection service builds on this module.
    from app.services import connection_service

    connection_service.on_dataset_activated(upload_id, profile, settings)
    return activated_payload()


def restore_sample(settings: Settings | None = None) -> dict:
    """Go back to the bundled sample dataset."""
    settings = settings or get_settings()
    if not has_dataset(settings.sample_dir):
        raise DatasetError("The bundled sample dataset is not available on this server.")
    copy_dataset(settings.sample_dir, settings.processed_dir)
    from app.services import connection_service

    connection_service.on_sample_restored(settings)
    return activated_payload()
