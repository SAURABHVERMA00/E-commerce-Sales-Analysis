from fastapi import APIRouter

from app.api.deps import ViewDep
from app.schemas.analytics import CancellationsResponse, FulfilmentSummaryResponse
from app.services import fulfilment_service

router = APIRouter(prefix="/fulfilment", tags=["Orders and fulfilment"])


@router.get("/summary", response_model=FulfilmentSummaryResponse, summary="Order statuses, channels and customer types")
def get_fulfilment_summary(view: ViewDep):
    """What happened to every order line, and how Amazon-fulfilled orders compare with
    merchant-fulfilled ones. Return rates are null where the data does not record returns."""
    return fulfilment_service.fulfilment_summary(view)


@router.get("/cancellations", response_model=CancellationsResponse, summary="Cancellation and return rates")
def get_cancellations(view: ViewDep):
    return fulfilment_service.cancellations(view)
