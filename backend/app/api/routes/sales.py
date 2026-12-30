from fastapi import APIRouter

from app.api.deps import ViewDep
from app.schemas.analytics import (
    MonthlySalesResponse,
    OrderValueDistributionResponse,
    SalesTrendsResponse,
    RegionSalesResponse,
)
from app.services import analytics_service

router = APIRouter(prefix="/sales", tags=["Sales"])


@router.get("/monthly", response_model=MonthlySalesResponse, summary="Monthly revenue, orders and order value")
def get_monthly_sales(view: ViewDep):
    return analytics_service.monthly_sales(view)


@router.get("/regions", response_model=RegionSalesResponse, summary="Revenue and orders by region, and top cities")
def get_region_sales(view: ViewDep):
    return analytics_service.region_sales(view)


@router.get("/trends", response_model=SalesTrendsResponse, summary="Daily and weekday trends")
def get_sales_trends(view: ViewDep):
    return analytics_service.sales_trends(view)


@router.get(
    "/order-value-distribution",
    response_model=OrderValueDistributionResponse,
    summary="Number of orders in each order-value band",
)
def get_order_value_distribution(view: ViewDep):
    return analytics_service.order_value_distribution(view)
