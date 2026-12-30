from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse

from app.api.deps import ViewDep
from app.schemas.analytics import InsightsResponse
from app.services import insight_service

router = APIRouter(prefix="/insights", tags=["Insights"])

LangParam = Annotated[
    Literal["en", "hi"],
    Query(description="Language of the sentences: English (en) or Hindi (hi). The numbers are the same in both."),
]


@router.get("", response_model=InsightsResponse, summary="Calculated insights and rule-based recommendations")
def get_insights(view: ViewDep, lang: LangParam = "en"):
    """Insights are templates filled with calculated numbers. A recommendation is returned
    only when its rule is met, together with the figures that triggered it."""
    return insight_service.build_insights(view, lang)


@router.get("/report", response_class=PlainTextResponse, summary="Download the insights as a Markdown report")
def download_report(view: ViewDep, lang: LangParam = "en"):
    return PlainTextResponse(
        insight_service.build_report_markdown(view, lang),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ecommerce-analytics-report.md"'},
    )
