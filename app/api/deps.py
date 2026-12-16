from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.models import UserModel
from app.db.session import get_db
from app.repositories.budget_repo import SqlAlchemyBudgetRepository
from app.repositories.expense_repo import (
    SqlAlchemyCategoryRepository,
    SqlAlchemyExpenseRepository,
)
from app.services.expense_service import ExpenseService
from app.services.report_service import ReportService


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> UserModel:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )

    try:
        user_id = decode_access_token(token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc

    user = db.get(UserModel, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists",
        )
    return user


def get_expense_service(db: Session = Depends(get_db)) -> ExpenseService:
    return ExpenseService(
        category_store=SqlAlchemyCategoryRepository(db),
        expense_store=SqlAlchemyExpenseRepository(db),
    )


def get_report_service(db: Session = Depends(get_db)) -> ReportService:
    return ReportService(
        repo=SqlAlchemyExpenseRepository(db),
        budget_repo=SqlAlchemyBudgetRepository(db),
    )


def get_budget_repo(db: Session = Depends(get_db)) -> SqlAlchemyBudgetRepository:
    return SqlAlchemyBudgetRepository(db)