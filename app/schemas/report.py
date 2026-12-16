from decimal import Decimal
from pydantic import BaseModel, Field, field_validator

from app.domain.expense import MAX_MONETARY_VALUE, quantize_money
from app.schemas.expense import ExactDecimal


class BudgetUpsertRequest(BaseModel):
    limit_amount: ExactDecimal

    @field_validator("limit_amount")
    @classmethod
    def validate_non_negative_limit(cls, v: Decimal) -> Decimal:
        if not v.is_finite() or v < Decimal("0.00"):
            raise ValueError("Budget limit cannot be negative")
        quantized = quantize_money(v)
        if quantized > MAX_MONETARY_VALUE:
            raise ValueError("Budget limit exceeds NUMERIC(12,2) limit")
        return quantized


class BudgetResponse(BaseModel):
    id: int
    user_id: int
    year: int = Field(ge=1970, le=9999)
    month: int = Field(ge=1, le=12)
    limit_amount: ExactDecimal


class CategoryBreakdownItem(BaseModel):
    category: str
    total: ExactDecimal


class MonthlySummaryResponse(BaseModel):
    year: int
    month: int
    total_spent: ExactDecimal
    by_category: list[CategoryBreakdownItem]
    budget_limit: ExactDecimal | None = None
    remaining_budget: ExactDecimal | None = None