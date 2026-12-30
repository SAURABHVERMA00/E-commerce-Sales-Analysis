from fastapi import APIRouter, HTTPException

from app.api.deps import UNPROCESSABLE
from app.schemas.datasets import (
    ActivateResponse, AutoSyncRequest, ConnectionStatus, ConnectorInfo, FetchRequest, InspectResponse,
)
from app.services import connection_service
from app.services.connectors import ConnectorError
from app.services.dataset_service import DatasetError

router = APIRouter(tags=["Store connection"])


def _fail(error: Exception):
    problems = error.problems if isinstance(error, DatasetError) else [str(error)]
    raise HTTPException(UNPROCESSABLE, {"message": "The store could not be read.", "problems": problems})


@router.get("/connectors", response_model=list[ConnectorInfo], summary="The stores and sources that can be connected")
def list_connectors():
    return connection_service.connector_list()


@router.post("/connectors/fetch", response_model=InspectResponse, summary="Fetch orders from a store and get a suggested column mapping")
def fetch_from_store(request: FetchRequest):
    """Step 1 of 2. Reads the orders and suggests which column is the date, the amount and so on.
    Confirm the mapping with POST /api/datasets/activate (the same step 2 as for an uploaded file);
    the connection is saved at that point, not before."""
    try:
        return connection_service.fetch_preview(request.connector, request.config)
    except (ConnectorError, DatasetError) as error:
        _fail(error)


@router.get("/connection", response_model=ConnectionStatus, summary="The connected store and its last sync")
def connection_status():
    return connection_service.status()


@router.post("/connection/sync", response_model=ActivateResponse, summary="Fetch the store's orders again")
def sync_now():
    """Repeats the fetch and rebuilds the data with the saved column mapping.
    If it fails, the dashboard keeps the data from the last successful sync."""
    try:
        return connection_service.sync()
    except (ConnectorError, DatasetError) as error:
        _fail(error)


@router.post("/connection/auto-sync", response_model=ConnectionStatus, summary="Sync automatically every N minutes (0 = off)")
def set_auto_sync(request: AutoSyncRequest):
    try:
        return connection_service.set_auto_sync(request.minutes)
    except ConnectorError as error:
        _fail(error)


@router.post("/connection/disconnect", response_model=ConnectionStatus, summary="Delete the saved credentials")
def disconnect():
    """Removes the stored key or token. The data already in the dashboard stays until it is replaced."""
    return connection_service.disconnect()
