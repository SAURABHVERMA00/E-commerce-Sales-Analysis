from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, UploadFile

from app.api.deps import UNPROCESSABLE
from app.core.config import get_settings
from app.schemas.analytics import DatasetInfo
from app.schemas.datasets import ActivateRequest, ActivateResponse, InspectResponse, StatusValuesResponse
from app.services import analytics_service, dataset_service
from app.services.data_store import get_store
from app.services.dataset_service import DatasetError

router = APIRouter(prefix="/datasets", tags=["Datasets"])
CHUNK_BYTES = 1024 * 1024
TOO_LARGE = 413


def _fail(error: DatasetError):
    raise HTTPException(UNPROCESSABLE, {"message": "The file cannot be used yet.", "problems": error.problems})


@router.get("/current", response_model=DatasetInfo, summary="The dataset the dashboard is showing")
def current_dataset():
    return analytics_service.dataset_payload(get_store())


@router.post("/inspect", response_model=InspectResponse, summary="Upload a file and get a suggested column mapping")
def inspect_dataset(file: UploadFile):
    """Step 1 of 2. Saves the file, reads it and suggests which column is the date, the amount,
    the product and so on. Nothing changes in the dashboard until the mapping is activated."""
    settings = get_settings()
    try:
        upload_id, path = dataset_service.new_upload_path(file.filename or "", settings)
    except DatasetError as error:
        _fail(error)

    limit = settings.max_upload_mb * 1024 * 1024
    written = 0
    with path.open("wb") as target:
        while chunk := file.file.read(CHUNK_BYTES):
            written += len(chunk)
            if written > limit:
                target.close()
                path.unlink(missing_ok=True)
                raise HTTPException(TOO_LARGE, f"The file is larger than the {settings.max_upload_mb} MB limit.")
            target.write(chunk)
    try:
        return dataset_service.inspect_upload(upload_id, file.filename or "upload", settings)
    except DatasetError as error:
        path.unlink(missing_ok=True)
        _fail(error)


@router.get("/status-values", response_model=StatusValuesResponse, summary="Distinct values of a column of the uploaded file")
def get_status_values(upload_id: Annotated[str, Query()], column: Annotated[str, Query()]):
    try:
        return dataset_service.status_values(upload_id, column)
    except DatasetError as error:
        _fail(error)


@router.post("/activate", response_model=ActivateResponse, summary="Clean the uploaded file and switch the dashboard to it")
def activate_dataset(request: ActivateRequest):
    """Step 2 of 2. Validates the mapping, cleans the file and replaces the active dataset.
    If anything is wrong the current dataset stays as it is and the problems are listed."""
    try:
        return dataset_service.activate_upload(request.upload_id, request.profile.model_dump())
    except DatasetError as error:
        _fail(error)


@router.post("/sample", response_model=ActivateResponse, summary="Switch back to the bundled sample dataset")
def use_sample_dataset():
    try:
        return dataset_service.restore_sample()
    except DatasetError as error:
        _fail(error)
