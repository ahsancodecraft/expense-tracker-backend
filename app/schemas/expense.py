from datetime import date
from decimal import Decimal
from typing import Annotated
from pydantic import BaseModel, BeforeValidator, Field, PlainSerializer, field_validator

from app.domain.expense import MAX_MONETARY_VALUE, quantize_money


def _parse_exact_decimal(value: object) -> Decimal:
    if isinstance(value, float):
        raise ValueError("Floating-point numbers are not allowed; provide a decimal string")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (str, int)):
        try:
            return Decimal(str(value))
        except Exception as exc:
            raise ValueError("Invalid decimal value") from exc
    raise ValueError("Amount must be a valid decimal string or integer")


ExactDecimal = Annotated[
    Decimal,
    BeforeValidator(_parse_exact_decimal),
    PlainSerializer(lambda v: f"{quantize_money(v):.2f}", return_type=str),
]


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def strip_and_validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Category name cannot be blank")
        return cleaned


class CategoryResponse(BaseModel):
    id: int
    user_id: int
    name: str


class ExpenseCreateRequest(BaseModel):
    category_id: int = Field(gt=0)
    amount: ExactDecimal
    expense_date: date
    note: str = Field(default="", max_length=500)

    @field_validator("amount")
    @classmethod
    def validate_positive_amount(cls, v: Decimal) -> Decimal:
        if not v.is_finite() or v <= Decimal("0.00"):
            raise ValueError("Expense amount must be strictly positive")
        quantized = quantize_money(v)
        if quantized <= Decimal("0.00"):
            raise ValueError("Expense amount must be strictly positive")
        if quantized > MAX_MONETARY_VALUE:
            raise ValueError("Expense amount exceeds NUMERIC(12,2) limit")
        return quantized


class ExpenseUpdateRequest(BaseModel):
    category_id: int | None = Field(default=None, gt=0)
    amount: ExactDecimal | None = None
    expense_date: date | None = None
    note: str | None = Field(default=None, max_length=500)

    @field_validator("amount")
    @classmethod
    def validate_optional_positive_amount(cls, v: Decimal | None) -> Decimal | None:
        if v is None:
            return None
        if not v.is_finite() or v <= Decimal("0.00"):
            raise ValueError("Expense amount must be strictly positive")
        quantized = quantize_money(v)
        if quantized <= Decimal("0.00"):
            raise ValueError("Expense amount must be strictly positive")
        if quantized > MAX_MONETARY_VALUE:
            raise ValueError("Expense amount exceeds NUMERIC(12,2) limit")
        return quantized


class ExpenseResponse(BaseModel):
    id: int
    user_id: int
    category_id: int
    amount: ExactDecimal
    expense_date: date
    note: str