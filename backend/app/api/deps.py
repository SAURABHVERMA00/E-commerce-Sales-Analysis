"""Shared request dependencies: filter validation and view lookup."""

from datetime import date
from typing import Annotated

from fastapi import Depends, HTTPException, Query

from app.services.data_store import AnalyticsView, Filters, get_store, get_view

ALL_REGIONS = {"", "all"}
UNPROCESSABLE = 422


def get_filters(
    start_date: Annotated[date | None, Query(description="First day to include (YYYY-MM-DD)")] = None,
    end_date: Annotated[date | None, Query(description="Last day to include (YYYY-MM-DD)")] = None,
    region: Annotated[str | None, Query(description="A region (state, country, ...) from /api/meta, or omit for all")] = None,
) -> Filters:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(UNPROCESSABLE, "start_date must not be after end_date")

    if region is not None:
        region = region.strip()
        if region.lower() in ALL_REGIONS:
            region = None
        elif region not in get_store().regions:
            raise HTTPException(
                UNPROCESSABLE, f"Unknown region '{region}'. See GET /api/meta for the list of valid regions."
            )
    return Filters(start_date=start_date, end_date=end_date, region=region)


def get_analytics_view(filters: Annotated[Filters, Depends(get_filters)]) -> AnalyticsView:
    return get_view(filters)


ViewDep = Annotated[AnalyticsView, Depends(get_analytics_view)]
