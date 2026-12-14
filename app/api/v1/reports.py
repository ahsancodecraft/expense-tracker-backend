import logging
import time
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.deps import UserModel, get_current_user, get_report_service
from app.schemas.report import CategoryBreakdownItem, MonthlySummaryResponse
from app.services.report_service import ReportService

logger = logging.getLogger("expense_tracker.reports")
router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/monthly", response_model=MonthlySummaryResponse, status_code=status.HTTP_200_OK)
def get_monthly_report(
    request: Request,
    year: int = Query(ge=1970, le=9999),
    month: int = Query(ge=1, le=12),
    current_user: UserModel = Depends(get_current_user),
    report_service: ReportService = Depends(get_report_service),
) -> MonthlySummaryResponse:
    started = time.perf_counter()
    try:
        summary = report_service.generate_monthly_report(
            user_id=current_user.id,
            year=year,
            month=month,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    request_id = getattr(request.state, "request_id", "unknown")
    logger.info(
        "monthly_report_generated request_id=%s user_id=%s year=%s month=%s latency_ms=%s",
        request_id,
        current_user.id,
        year,
        month,
        latency_ms,
    )

    breakdown = [
        CategoryBreakdownItem(category=cat_name, total=total)
        for cat_name, total in sorted(summary.category_totals.items())
    ]

    return MonthlySummaryResponse(
        year=summary.year,
        month=summary.month,
        total_spent=summary.total_spent,
        by_category=breakdown,
        budget_limit=summary.budget_limit,
        remaining_budget=summary.remaining_budget,
    )