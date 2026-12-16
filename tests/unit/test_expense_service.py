from datetime import date
from decimal import Decimal
import pytest

from app.domain.expense import Category, ExpenseEntry
from app.services.expense_service import (
    ConflictError,
    ExpenseFilter,
    ExpenseService,
    NotFoundError,
    OwnershipError,
)


class InMemoryCategoryStore:
    def __init__(self) -> None:
        self.items: dict[int, Category] = {}
        self.expenses_by_cat: dict[tuple[int, int], bool] = {}
        self._seq = 1

    def get_by_id(self, category_id: int) -> Category | None:
        return self.items.get(category_id)

    def get_by_user_and_name(self, user_id: int, name: str) -> Category | None:
        target = name.strip().lower()
        for cat in self.items.values():
            if cat.user_id == user_id and cat.name.strip().lower() == target:
                return cat
        return None

    def list_by_user(self, user_id: int) -> list[Category]:
        return [c for c in self.items.values() if c.user_id == user_id]

    def add(self, category: Category) -> Category:
        category.id = self._seq
        self._seq += 1
        self.items[category.id] = category
        return category

    def has_expenses(self, user_id: int, category_id: int) -> bool:
        return self.expenses_by_cat.get((user_id, category_id), False)

    def delete(self, user_id: int, category_id: int) -> None:
        cat = self.items.get(category_id)
        if cat and cat.user_id == user_id:
            del self.items[category_id]


class InMemoryExpenseStore:
    def __init__(self, cat_store: InMemoryCategoryStore) -> None:
        self.cat_store = cat_store
        self.items: dict[int, ExpenseEntry] = {}
        self._seq = 1

    def get_by_id(self, expense_id: int) -> ExpenseEntry | None:
        return self.items.get(expense_id)

    def add(self, expense: ExpenseEntry) -> ExpenseEntry:
        expense.id = self._seq
        self._seq += 1
        self.items[expense.id] = expense
        self.cat_store.expenses_by_cat[(expense.user_id, expense.category_id)] = True
        return expense

    def update(self, expense: ExpenseEntry) -> ExpenseEntry:
        assert expense.id is not None
        self.items[expense.id] = expense
        return expense

    def delete(self, user_id: int, expense_id: int) -> None:
        exp = self.items.get(expense_id)
        if exp and exp.user_id == user_id:
            del self.items[expense_id]

    def list_filtered(self, user_id: int, filters: ExpenseFilter) -> list[ExpenseEntry]:
        rows = [e for e in self.items.values() if e.user_id == user_id]
        if filters.category_id is not None:
            rows = [e for e in rows if e.category_id == filters.category_id]
        if filters.start_date is not None:
            rows = [e for e in rows if e.spent_date >= filters.start_date]
        if filters.end_date is not None:
            rows = [e for e in rows if e.spent_date <= filters.end_date]
        return rows[filters.offset : filters.offset + filters.limit]


def test_duplicate_category_same_user_raises_conflict_but_allowed_for_other_user():
    cat_store = InMemoryCategoryStore()
    exp_store = InMemoryExpenseStore(cat_store)
    service = ExpenseService(cat_store, exp_store)

    c1 = service.create_category(user_id=1, name="Food")
    assert c1.id is not None

    with pytest.raises(ConflictError):
        service.create_category(user_id=1, name="food")

    c2 = service.create_category(user_id=2, name="Food")
    assert c2.user_id == 2


def test_cross_user_category_injection_raises_ownership_error():
    cat_store = InMemoryCategoryStore()
    exp_store = InMemoryExpenseStore(cat_store)
    service = ExpenseService(cat_store, exp_store)

    user1_cat = service.create_category(user_id=1, name="Housing")
    assert user1_cat.id is not None

    with pytest.raises(OwnershipError):
        service.create_expense(
            user_id=2,
            category_id=user1_cat.id,
            amount=Decimal("50.00"),
            spent_date=date(2026, 12, 5),
        )


def test_delete_category_with_expenses_raises_conflict():
    cat_store = InMemoryCategoryStore()
    exp_store = InMemoryExpenseStore(cat_store)
    service = ExpenseService(cat_store, exp_store)

    food = service.create_category(user_id=1, name="Food")
    assert food.id is not None
    service.create_expense(
        user_id=1,
        category_id=food.id,
        amount=Decimal("12.50"),
        spent_date=date(2026, 12, 2),
    )

    with pytest.raises(ConflictError):
        service.delete_category(user_id=1, category_id=food.id)


def test_list_expenses_filters_and_pagination():
    cat_store = InMemoryCategoryStore()
    exp_store = InMemoryExpenseStore(cat_store)
    service = ExpenseService(cat_store, exp_store)

    food = service.create_category(user_id=1, name="Food")
    assert food.id is not None

    service.create_expense(user_id=1, category_id=food.id, amount=Decimal("10.00"), spent_date=date(2026, 12, 1))
    service.create_expense(user_id=1, category_id=food.id, amount=Decimal("20.00"), spent_date=date(2026, 12, 5))
    service.create_expense(user_id=1, category_id=food.id, amount=Decimal("30.00"), spent_date=date(2026, 12, 10))

    page = service.list_expenses(
        user_id=1,
        filters=ExpenseFilter(
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 10),
            category_id=food.id,
            offset=1,
            limit=1,
        ),
    )
    assert len(page) == 1
    assert page[0].amount == Decimal("20.00")


def test_update_and_delete_other_user_expense_raises_ownership_error():
    cat_store = InMemoryCategoryStore()
    exp_store = InMemoryExpenseStore(cat_store)
    service = ExpenseService(cat_store, exp_store)

    cat = service.create_category(user_id=1, name="Transport")
    assert cat.id is not None
    exp = service.create_expense(user_id=1, category_id=cat.id, amount=Decimal("15.00"), spent_date=date(2026, 12, 3))
    assert exp.id is not None

    with pytest.raises(OwnershipError):
        service.update_expense(user_id=2, expense_id=exp.id, amount=Decimal("99.00"))

    with pytest.raises(OwnershipError):
        service.delete_expense(user_id=2, expense_id=exp.id)

    service.delete_expense(user_id=1, expense_id=exp.id)
    with pytest.raises(NotFoundError):
        service.delete_expense(user_id=1, expense_id=exp.id)