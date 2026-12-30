from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import UNPROCESSABLE, ViewDep
from app.schemas.analytics import CategoryBreakdownResponse, ProductPerformanceResponse, TopProductsResponse
from app.services import product_service
from app.services.data_store import get_store

router = APIRouter(prefix="/products", tags=["Products"])

ProductSort = Literal["revenue", "quantity", "orders", "avg_unit_price", "returns", "product", "category"]


@router.get("/top", response_model=TopProductsResponse, summary="Top products by revenue or quantity")
def get_top_products(
    view: ViewDep,
    sort_by: Annotated[Literal["revenue", "quantity"], Query(description="Ranking measure")] = "revenue",
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    return product_service.top_products(view, sort_by, limit)


@router.get("/performance", response_model=ProductPerformanceResponse, summary="Product table and revenue concentration")
def get_product_performance(
    view: ViewDep,
    sort_by: ProductSort = "revenue",
    order: Literal["asc", "desc"] = "desc",
    limit: Annotated[int, Query(ge=1, le=5000)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
    search: Annotated[str | None, Query(max_length=100, description="Match on product name or style code")] = None,
    category: Annotated[str | None, Query(description="Only list products in this category")] = None,
):
    if category is not None and category not in get_store().categories:
        raise HTTPException(UNPROCESSABLE, f"Unknown category '{category}'. See GET /api/meta for valid categories.")
    return product_service.product_performance(view, sort_by, order, limit, offset, search, category)


@router.get("/categories", response_model=CategoryBreakdownResponse, summary="Revenue by category and by size")
def get_category_breakdown(view: ViewDep):
    return product_service.category_breakdown(view)
