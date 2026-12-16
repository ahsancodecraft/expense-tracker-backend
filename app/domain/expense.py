from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

MAX_MONETARY_VALUE = Decimal("9999999999.99")  # PostgreSQL NUMERIC(12, 2) max


def _validate_decimal(value: Decimal, field_name: str) -> Decimal:
    if isinstance(value, float) or not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal instance, never float")
    if not value.is_finite():
        raise ValueError(f"{field_name} must be a finite Decimal")
    return value


def quantize_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Category:
    def __init__(self, user_id: int, name: str, category_id: int | None = None):
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValueError("Category name must not be empty")
        self.id = category_id
        self.user_id = user_id
        self.name = cleaned_name

    def assert_owned_by(self, user_id: int) -> None:
        if self.user_id != user_id:
            raise PermissionError("Category does not belong to the authenticated user")


class ExpenseEntry:
    def __init__(
        self,
        user_id: int,
        category_id: int,
        amount: Decimal,
        spent_date: date,
        note: str = "",
        entry_id: int | None = None,
    ):
        _validate_decimal(amount, "Expense amount")
        if amount <= Decimal("0.00"):
            raise ValueError("Expense amount must be strictly positive")

        quantized = quantize_money(amount)
        if quantized <= Decimal("0.00"):
            raise ValueError("Expense amount must be strictly positive")
        if quantized > MAX_MONETARY_VALUE:
            raise ValueError("Expense amount exceeds NUMERIC(12,2) limit")

        if not isinstance(spent_date, date):
            raise TypeError("spent_date must be a datetime.date instance")

        self.id = entry_id
        self.user_id = user_id
        self.category_id = category_id
        self._amount: Decimal = quantized
        self.spent_date = spent_date
        self.note = note.strip() if note else ""

    @property
    def amount(self) -> Decimal:
        return self._amount

    def update_amount(self, new_amount: Decimal) -> None:
        _validate_decimal(new_amount, "Updated amount")
        if new_amount <= Decimal("0.00"):
            raise ValueError("Updated amount must be positive")

        quantized = quantize_money(new_amount)
        if quantized <= Decimal("0.00"):
            raise ValueError("Updated amount must be positive")
        if quantized > MAX_MONETARY_VALUE:
            raise ValueError("Updated amount exceeds NUMERIC(12,2) limit")

        self._amount = quantized


class MonthlyBudget:
    def __init__(
        self,
        user_id: int,
        year: int,
        month: int,
        limit_amount: Decimal,
        budget_id: int | None = None,
    ):
        if not (1 <= month <= 12):
            raise ValueError("Month must be between 1 and 12")
        if year < 1970 or year > 9999:
            raise ValueError("Year must be a valid 4-digit year")

        _validate_decimal(limit_amount, "Budget limit")
        if limit_amount < Decimal("0.00"):
            raise ValueError("Budget limit cannot be negative")

        quantized = quantize_money(limit_amount)
        if quantized > MAX_MONETARY_VALUE:
            raise ValueError("Budget limit exceeds NUMERIC(12,2) limit")

        self.id = budget_id
        self.user_id = user_id
        self.year = year
        self.month = month
        self.limit_amount: Decimal = quantized