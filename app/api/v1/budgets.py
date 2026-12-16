from fastapi import APIRouter, Depends, HTTPException, Path, status

from app.api.deps import get_budget_repo, get_current_user
from app.db.models import UserModel
from app.repositories.budget_repo import SqlAlchemyBudgetRepository
from app.schemas.report import BudgetResponse, BudgetUpsertRequest

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.put("/{year}/{month}", response_model=BudgetResponse, status_code=status.HTTP_200_OK)
def upsert_monthly_budget(
    year: int = Path(ge=1970, le=9999),
    month: int = Path(ge=1, le=12),
    payload: BudgetUpsertRequest = ...,
    current_user: UserModel = Depends(get_current_user),
    budget_repo: SqlAlchemyBudgetRepository = Depends(get_budget_repo),
) -> BudgetResponse:
    try:
        budget = budget_repo.upsert(
            user_id=current_user.id,
            year=year,
            month=month,
            limit_amount=payload.limit_amount,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    assert budget.id is not None
    return BudgetResponse(
        id=budget.id,
        user_id=budget.user_id,
        year=budget.year,
        month=budget.month,
        limit_amount=budget.limit_amount,
    )