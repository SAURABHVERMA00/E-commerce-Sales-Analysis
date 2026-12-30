"""FastAPI application entry point.

Run from the backend folder:  uvicorn app.main:app --reload --port 8000
Interactive documentation:    http://localhost:8000/docs
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import connections, datasets, fulfilment, insights, overview, products, sales
from app.core.config import get_settings
from app.services import connection_service
from app.services.data_store import DataNotAvailableError, get_store

logger = logging.getLogger("ecommerce_analytics")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load the dataset once at startup so the first request is fast.
    try:
        store = get_store()
        logger.info("Loaded %s billed lines and %s cancelled lines", len(store.sales), len(store.cancelled))
    except DataNotAvailableError as error:
        logger.error("Dataset not available at startup: %s", error)
    # Keeps a connected store up to date when automatic sync is switched on.
    stop_auto_sync = connection_service.start_auto_sync()
    yield
    stop_auto_sync.set()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Analytics API for e-commerce order data. It starts with a bundled sample (an Indian apparel "
        "seller's Amazon.in orders, April to June 2022); any CSV or Excel file of orders can replace it "
        "through the /api/datasets endpoints, and a store (Shopify, WooCommerce or any URL) can be connected "
        "through /api/connectors. Every analytics endpoint accepts the optional `start_date`, "
        "`end_date` and `region` filters. 'Net' means gross sales minus returns."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(DataNotAvailableError)
async def data_not_available_handler(_: Request, error: DataNotAvailableError):
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": str(error)})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, error: Exception):
    logger.exception("Unhandled error on %s", request.url.path, exc_info=error)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error while calculating analytics."},
    )


for router in (overview.router, sales.router, products.router, fulfilment.router, insights.router, datasets.router, connections.router):
    app.include_router(router, prefix="/api")


@app.get("/health", tags=["Health"], summary="Liveness check")
def health():
    return {"status": "ok"}
