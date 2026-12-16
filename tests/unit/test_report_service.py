from datetime import date
from decimal import Decimal
import pytest

from app.domain.summary import MonthlySummary
from app.services.report_service import ReportService


class FakeExpenseRepo:
    def __init__(self, rows: list[tuple[str, Decimal]]) -> None:
        self._rows = rows
        self.calls: list[tuple[int, int, int]] = []

    def sum_by_category(
        self, user_id: int, year: int, month: int
    ) -> list[tuple[str, Decimal]]:
        self.calls.append((user_id, year, month))
        return self._rows


class FakeBudgetRepo:
    def __init__(self, limit: Decimal | None) -> None:
        self._limit = limit

    def get_budget_limit(
        self, user_id: int, year: int, month: int
    ) -> Decimal | None:
        return self._limit


class FakeTextExporter:
    def export(self, summary: MonthlySummary) -> str:
        return (
            f"{summary.year}-{summary.month:02d}: "
            f"spent={summary.total_spent}, remaining={summary.remaining_budget}"
        )


def test_report_service_computes_totals_and_variance():
    repo = FakeExpenseRepo(
        [
            ("Food", Decimal("10.10")),
            ("Transport", Decimal("20.20")),
        ]
    )
    budget_repo = FakeBudgetRepo(Decimal("100.00"))
    service = ReportService(repo=repo, budget_repo=budget_repo)

    report = service.generate_monthly_report(user_id=7, year=2026, month=12)

    assert repo.calls == [(7, 2026, 12)]
    assert report.total_spent == Decimal("30.30")
    assert report.remaining_budget == Decimal("69.70")
    assert report.category_totals == {
        "Food": Decimal("10.10"),
        "Transport": Decimal("20.20"),
    }


def test_report_service_empty_month_returns_zero_decimal():
    repo = FakeExpenseRepo([])
    service = ReportService(repo=repo)

    report = service.generate_monthly_report(user_id=1, year=2026, month=11)

    assert report.total_spent == Decimal("0.00")
    assert report.category_totals == {}
    assert report.remaining_budget is None


def test_month_date_bounds_handles_december_rollover():
    start, end = ReportService.month_date_bounds(2026, 12)
    assert start == date(2026, 12, 1)
    assert end == date(2027, 1, 1)


def test_report_service_rejects_invalid_month():
    service = ReportService(repo=FakeExpenseRepo([]))
    with pytest.raises(ValueError, match="between 1 and 12"):
        service.generate_monthly_report(user_id=1, year=2026, month=13)


def test_report_service_exporter_protocol():
    service = ReportService(repo=FakeExpenseRepo([("Food", Decimal("25.00"))]))
    rendered = service.export_monthly_report(
        exporter=FakeTextExporter(),
        user_id=1,
        year=2026,
        month=12,
        budget_limit=Decimal("50.00"),
    )
    assert rendered == "2026-12: spent=25.00, remaining=25.00"