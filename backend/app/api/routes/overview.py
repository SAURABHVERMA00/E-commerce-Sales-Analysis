from fastapi import APIRouter

from app.api.deps import ViewDep
from app.schemas.analytics import MetaResponse, OverviewResponse, RefreshResponse
from app.services import analytics_service
from app.services.data_store import get_store, reload_store

router = APIRouter(tags=["Overview"])


@router.get("/overview", response_model=OverviewResponse, summary="Headline KPIs")
def get_overview(view: ViewDep):
    """Revenue, orders, products, order value and cancellations for the selected filters."""
    return analytics_service.overview(view)


@router.get("/meta", response_model=MetaResponse, summary="Filter options and data-quality log")
def get_meta():
    """Date range, states and categories available for filtering, plus how raw rows were classified."""
    return analytics_service.meta(get_store())


@router.post("/refresh", response_model=RefreshResponse, summary="Reload data and clear cached results")
def refresh_data():
    store = reload_store()
    return {"status": "reloaded", "loaded_at": store.loaded_at, "sales_rows": len(store.sales)}
