from datetime import date
from decimal import Decimal
from typing import Protocol

from app.domain.expense import quantize_money
from app.domain.summary import MonthlySummary


class ExpenseRepository(Protocol):
    def sum_by_category(
        self, user_id: int, year: int, month: int
    ) -> list[tuple[str, Decimal]]:
        ...


class BudgetRepository(Protocol):
    def get_budget_limit(
        self, user_id: int, year: int, month: int
    ) -> Decimal | None:
        ...


class ReportExporter(Protocol):
    def export(self, summary: MonthlySummary) -> bytes | str:
        ...


class ReportService:
    def __init__(
        self,
        repo: ExpenseRepository,
        budget_repo: BudgetRepository | None = None,
    ) -> None:
        self.repo = repo
        self.budget_repo = budget_repo

    @staticmethod
    def _validate_period(year: int, month: int) -> None:
        if not (1970 <= year <= 9999):
            raise ValueError("Year must be a valid 4-digit year")
        if not (1 <= month <= 12):
            raise ValueError("Month must be between 1 and 12")

    @staticmethod
    def month_date_bounds(year: int, month: int) -> tuple[date, date]:
        ReportService._validate_period(year, month)
        start_date = date(year, month, 1)
        if month == 12:
            next_month_date = date(year + 1, 1, 1)
        else:
            next_month_date = date(year, month + 1, 1)
        return start_date, next_month_date

    def generate_monthly_report(
        self,
        user_id: int,
        year: int,
        month: int,
        budget_limit: Decimal | None = None,
    ) -> MonthlySummary:
        self._validate_period(year, month)

        rows = self.repo.sum_by_category(user_id=user_id, year=year, month=month)
        category_totals: dict[str, Decimal] = {}

        for category_name, raw_total in rows:
            if not isinstance(raw_total, Decimal):
                raise TypeError("Aggregated category total must be a Decimal")
            quantized_total = quantize_money(raw_total)
            category_totals[category_name] = (
                category_totals.get(category_name, Decimal("0.00")) + quantized_total
            )

        resolved_budget: Decimal | None = budget_limit
        if resolved_budget is None and self.budget_repo is not None:
            fetched_limit = self.budget_repo.get_budget_limit(
                user_id=user_id, year=year, month=month
            )
            if fetched_limit is not None:
                if not isinstance(fetched_limit, Decimal):
                    raise TypeError("Budget limit must be a Decimal")
                resolved_budget = quantize_money(fetched_limit)

        return MonthlySummary(
            year=year,
            month=month,
            category_totals=category_totals,
            budget_limit=resolved_budget,
        )

    def export_monthly_report(
        self,
        exporter: ReportExporter,
        user_id: int,
        year: int,
        month: int,
        budget_limit: Decimal | None = None,
    ) -> bytes | str:
        summary = self.generate_monthly_report(
            user_id=user_id,
            year=year,
            month=month,
            budget_limit=budget_limit,
        )
        return exporter.export(summary)