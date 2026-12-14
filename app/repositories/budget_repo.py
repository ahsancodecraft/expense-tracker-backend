from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import MonthlyBudgetModel
from app.domain.expense import MonthlyBudget, quantize_money


class SqlAlchemyBudgetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _to_domain(row: MonthlyBudgetModel) -> MonthlyBudget:
        return MonthlyBudget(
            user_id=row.user_id,
            year=row.year,
            month=row.month,
            limit_amount=quantize_money(Decimal(str(row.limit_amount))),
            budget_id=row.id,
        )

    def upsert(
        self, user_id: int, year: int, month: int, limit_amount: Decimal
    ) -> MonthlyBudget:
        quantized = quantize_money(limit_amount)
        stmt = select(MonthlyBudgetModel).where(
            MonthlyBudgetModel.user_id == user_id,
            MonthlyBudgetModel.year == year,
            MonthlyBudgetModel.month == month,
        )
        row = self.db.scalar(stmt)
        if row is not None:
            row.limit_amount = quantized
        else:
            row = MonthlyBudgetModel(
                user_id=user_id,
                year=year,
                month=month,
                limit_amount=quantized,
            )
            self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return self._to_domain(row)

    def get_budget_limit(
        self, user_id: int, year: int, month: int
    ) -> Decimal | None:
        stmt = select(MonthlyBudgetModel.limit_amount).where(
            MonthlyBudgetModel.user_id == user_id,
            MonthlyBudgetModel.year == year,
            MonthlyBudgetModel.month == month,
        )
        val = self.db.scalar(stmt)
        return quantize_money(Decimal(str(val))) if val is not None else None