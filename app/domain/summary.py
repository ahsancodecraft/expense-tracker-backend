from dataclasses import dataclass
from decimal import Decimal
from app.domain.expense import quantize_money


@dataclass
class MonthlySummary:
    year: int
    month: int
    category_totals: dict[str, Decimal]
    budget_limit: Decimal | None = None

    @property
    def total_spent(self) -> Decimal:
        total = sum(self.category_totals.values(), Decimal("0.00"))
        return quantize_money(total)

    @property
    def remaining_budget(self) -> Decimal | None:
        if self.budget_limit is None:
            return None
        return quantize_money(self.budget_limit - self.total_spent)