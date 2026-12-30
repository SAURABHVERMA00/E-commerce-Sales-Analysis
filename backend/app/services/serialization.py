"""Helpers that turn Pandas objects into plain JSON-safe Python values."""

import json
import math

import pandas as pd


def to_records(frame: pd.DataFrame, columns: dict[str, str]) -> list[dict]:
    """Select and rename columns, then convert rows to dictionaries.

    Going through `DataFrame.to_json` converts NumPy numbers to native types
    and NaN / NA to null in one step.
    """
    selected = frame[list(columns)].rename(columns=columns)
    for name in selected.columns:
        column = selected[name]
        if isinstance(column.dtype, pd.PeriodDtype):
            selected[name] = column.astype(str)
        elif pd.api.types.is_datetime64_any_dtype(column):
            selected[name] = column.dt.strftime("%Y-%m-%d")
        elif isinstance(column.dtype, pd.CategoricalDtype):
            selected[name] = column.astype(str)
    return json.loads(selected.to_json(orient="records"))


def number(value, default: float | None = 0.0) -> float | None:
    """A float that is safe to serialise: NaN and infinity become `default`."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default


def share(part: float, total: float) -> float:
    """Percentage of `part` in `total`, 0 when the total is zero."""
    return float(part) / float(total) * 100 if total else 0.0
