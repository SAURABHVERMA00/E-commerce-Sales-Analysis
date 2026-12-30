"""Rebuild the bundled sample dataset (backend/app/data/sample/) from the raw
Amazon export, and make it the active dataset.

Run from the backend folder:  python -m scripts.build_processed_data
"""

from app.core.config import get_settings
from app.services.data_store import build_sample_dataset, copy_dataset

if __name__ == "__main__":
    settings = get_settings()
    result = build_sample_dataset(settings)
    copy_dataset(settings.sample_dir, settings.processed_dir)
    print(f"Sample dataset written: {result['billed_lines']:,} billed lines, {result['cancelled_lines']:,} cancelled lines")
