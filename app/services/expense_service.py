from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from app.domain.expense import Category, ExpenseEntry, quantize_money


class OwnershipError(PermissionError):
    """Raised when a user attempts to access or reference another user's resource."""


class ConflictError(ValueError):
    """Raised when an operation violates uniqueness or active-reference constraints."""


class NotFoundError(LookupError):
    """Raised when a requested resource does not exist."""


@dataclass
class ExpenseFilter:
    start_date: date | None = None
    end_date: date | None = None
    category_id: int | None = None
    offset: int = 0
    limit: int = 20


class CategoryStore(Protocol):
    def get_by_id(self, category_id: int) -> Category | None:
        ...

    def get_by_user_and_name(self, user_id: int, name: str) -> Category | None:
        ...

    def list_by_user(self, user_id: int) -> list[Category]:
        ...

    def add(self, category: Category) -> Category:
        ...

    def has_expenses(self, user_id: int, category_id: int) -> bool:
        ...

    def delete(self, user_id: int, category_id: int) -> None:
        ...


class ExpenseStore(Protocol):
    def get_by_id(self, expense_id: int) -> ExpenseEntry | None:
        ...

    def add(self, expense: ExpenseEntry) -> ExpenseEntry:
        ...

    def update(self, expense: ExpenseEntry) -> ExpenseEntry:
        ...

    def delete(self, user_id: int, expense_id: int) -> None:
        ...

    def list_filtered(self, user_id: int, filters: ExpenseFilter) -> list[ExpenseEntry]:
        ...


class ExpenseService:
    def __init__(self, category_store: CategoryStore, expense_store: ExpenseStore) -> None:
        self.category_store = category_store
        self.expense_store = expense_store

    def create_category(self, user_id: int, name: str) -> Category:
        candidate = Category(user_id=user_id, name=name)
        existing = self.category_store.get_by_user_and_name(user_id, candidate.name)
        if existing is not None:
            raise ConflictError(f"Category '{candidate.name}' already exists for this user")
        return self.category_store.add(candidate)

    def list_categories(self, user_id: int) -> list[Category]:
        return self.category_store.list_by_user(user_id)

    def delete_category(self, user_id: int, category_id: int) -> None:
        category = self.category_store.get_by_id(category_id)
        if category is None:
            raise NotFoundError("Category not found")
        if category.user_id != user_id:
            raise OwnershipError("Cannot delete another user's category")
        if self.category_store.has_expenses(user_id=user_id, category_id=category_id):
            raise ConflictError("Cannot delete category with existing expenses")
        self.category_store.delete(user_id=user_id, category_id=category_id)

    def _require_owned_category(self, user_id: int, category_id: int) -> Category:
        category = self.category_store.get_by_id(category_id)
        if category is None:
            raise NotFoundError("Category not found")
        if category.user_id != user_id:
            raise OwnershipError("Cross-user category reference is forbidden")
        return category

    def create_expense(
        self,
        user_id: int,
        category_id: int,
        amount: Decimal,
        spent_date: date,
        note: str = "",
    ) -> ExpenseEntry:
        self._require_owned_category(user_id=user_id, category_id=category_id)
        entry = ExpenseEntry(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            spent_date=spent_date,
            note=note,
        )
        return self.expense_store.add(entry)

    def list_expenses(self, user_id: int, filters: ExpenseFilter | None = None) -> list[ExpenseEntry]:
        active_filters = filters or ExpenseFilter()
        if active_filters.offset < 0 or active_filters.limit <= 0:
            raise ValueError("Invalid pagination parameters")
        if (
            active_filters.start_date is not None
            and active_filters.end_date is not None
            and active_filters.start_date > active_filters.end_date
        ):
            raise ValueError("start_date cannot be after end_date")
        if active_filters.category_id is not None:
            self._require_owned_category(user_id=user_id, category_id=active_filters.category_id)
        return self.expense_store.list_filtered(user_id=user_id, filters=active_filters)

    def update_expense(
        self,
        user_id: int,
        expense_id: int,
        amount: Decimal | None = None,
        category_id: int | None = None,
        spent_date: date | None = None,
        note: str | None = None,
    ) -> ExpenseEntry:
        entry = self.expense_store.get_by_id(expense_id)
        if entry is None:
            raise NotFoundError("Expense not found")
        if entry.user_id != user_id:
            raise OwnershipError("Cannot modify another user's expense")

        if category_id is not None:
            self._require_owned_category(user_id=user_id, category_id=category_id)
            entry.category_id = category_id

        if amount is not None:
            entry.update_amount(amount)

        if spent_date is not None:
            entry.spent_date = spent_date

        if note is not None:
            entry.note = note.strip()

        entry._amount = quantize_money(entry.amount)
        return self.expense_store.update(entry)

    def delete_expense(self, user_id: int, expense_id: int) -> None:
        entry = self.expense_store.get_by_id(expense_id)
        if entry is None:
            raise NotFoundError("Expense not found")
        if entry.user_id != user_id:
            raise OwnershipError("Cannot delete another user's expense")
        self.expense_store.delete(user_id=user_id, expense_id=expense_id)