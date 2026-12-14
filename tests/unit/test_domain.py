from datetime import date
from decimal import Decimal
import pytest

from app.domain.expense import Category, ExpenseEntry, MonthlyBudget
from app.domain.summary import MonthlySummary


def test_expense_rejects_non_positive_amount():
    with pytest.raises(ValueError, match="strictly positive"):
        ExpenseEntry(
            user_id=1,
            category_id=2,
            amount=Decimal("0.00"),
            spent_date=date(2026, 12, 1),
        )


def test_expense_rejects_negative_amount():
    with pytest.raises(ValueError, match="strictly positive"):
        ExpenseEntry(
            user_id=1,
            category_id=2,
            amount=Decimal("-15.50"),
            spent_date=date(2026, 12, 1),
        )


def test_expense_rejects_float_to_prevent_drift():
    with pytest.raises(TypeError, match="Decimal"):
        ExpenseEntry(
            user_id=1,
            category_id=2,
            amount=10.10,  # type: ignore[arg-type]
            spent_date=date(2026, 12, 1),
        )


def test_expense_quantizes_round_half_up_and_strips_note():
    entry = ExpenseEntry(
        user_id=1,
        category_id=2,
        amount=Decimal("10.125"),
        spent_date=date(2026, 12, 1),
        note="  Lunch at cafe  ",
    )
    assert entry.amount == Decimal("10.13")
    assert entry.note == "Lunch at cafe"


def test_expense_update_amount_validates_and_quantizes():
    entry = ExpenseEntry(
        user_id=1,
        category_id=2,
        amount=Decimal("20.00"),
        spent_date=date(2026, 12, 1),
    )
    entry.update_amount(Decimal("35.555"))
    assert entry.amount == Decimal("35.56")

    with pytest.raises(ValueError, match="positive"):
        entry.update_amount(Decimal("0.00"))


def test_category_ownership_check():
    cat = Category(user_id=1, name="  Food  ", category_id=10)
    assert cat.name == "Food"
    cat.assert_owned_by(1)  # Should succeed

    with pytest.raises(PermissionError):
        cat.assert_owned_by(2)


def test_monthly_budget_validation():
    budget = MonthlyBudget(user_id=1, year=2026, month=12, limit_amount=Decimal("500.5"))
    assert budget.limit_amount == Decimal("500.50")

    with pytest.raises(ValueError, match="between 1 and 12"):
        MonthlyBudget(user_id=1, year=2026, month=13, limit_amount=Decimal("500.00"))


def test_monthly_summary_exact_decimal_addition_and_variance():
    summary = MonthlySummary(
        year=2026,
        month=12,
        category_totals={"Food": Decimal("10.10"), "Transport": Decimal("20.20")},
        budget_limit=Decimal("100.00"),
    )
    assert summary.total_spent == Decimal("30.30")
    assert summary.remaining_budget == Decimal("69.70")


def test_monthly_summary_empty_and_no_budget():
    summary = MonthlySummary(year=2026, month=12, category_totals={}, budget_limit=None)
    assert summary.total_spent == Decimal("0.00")
    assert summary.remaining_budget is None