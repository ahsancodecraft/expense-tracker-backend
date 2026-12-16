from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import CategoryModel, ExpenseModel
from app.domain.expense import Category, ExpenseEntry, quantize_money
from app.services.expense_service import ConflictError, ExpenseFilter, NotFoundError
from app.services.report_service import ReportService


class SqlAlchemyCategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _to_domain(row: CategoryModel) -> Category:
        return Category(user_id=row.user_id, name=row.name, category_id=row.id)

    def get_by_id(self, category_id: int) -> Category | None:
        row = self.db.get(CategoryModel, category_id)
        return self._to_domain(row) if row else None

    def get_by_user_and_name(self, user_id: int, name: str) -> Category | None:
        stmt = select(CategoryModel).where(
            CategoryModel.user_id == user_id,
            func.lower(CategoryModel.name) == name.strip().lower(),
        )
        row = self.db.scalar(stmt)
        return self._to_domain(row) if row else None

    def list_by_user(self, user_id: int) -> list[Category]:
        stmt = (
            select(CategoryModel)
            .where(CategoryModel.user_id == user_id)
            .order_by(CategoryModel.id.asc())
        )
        rows = self.db.scalars(stmt).all()
        return [self._to_domain(r) for r in rows]

    def add(self, category: Category) -> Category:
        row = CategoryModel(user_id=category.user_id, name=category.name)
        self.db.add(row)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(f"Category '{category.name}' already exists for this user") from exc
        self.db.refresh(row)
        return self._to_domain(row)

    def has_expenses(self, user_id: int, category_id: int) -> bool:
        stmt = (
            select(func.count(ExpenseModel.id))
            .where(
                ExpenseModel.user_id == user_id,
                ExpenseModel.category_id == category_id,
            )
        )
        count = self.db.scalar(stmt) or 0
        return count > 0

    def delete(self, user_id: int, category_id: int) -> None:
        row = self.db.get(CategoryModel, category_id)
        if row is None or row.user_id != user_id:
            return
        if self.has_expenses(user_id=user_id, category_id=category_id):
            raise ConflictError("Cannot delete category with existing expenses")
        self.db.delete(row)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("Category is referenced by existing expenses") from exc


class SqlAlchemyExpenseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _to_domain(row: ExpenseModel) -> ExpenseEntry:
        return ExpenseEntry(
            user_id=row.user_id,
            category_id=row.category_id,
            amount=quantize_money(Decimal(str(row.amount))),
            spent_date=row.expense_date,
            note=row.description,
            entry_id=row.id,
        )

    def get_by_id(self, expense_id: int) -> ExpenseEntry | None:
        row = self.db.get(ExpenseModel, expense_id)
        return self._to_domain(row) if row else None

    def add(self, expense: ExpenseEntry) -> ExpenseEntry:
        row = ExpenseModel(
            user_id=expense.user_id,
            category_id=expense.category_id,
            amount=expense.amount,
            description=expense.note,
            expense_date=expense.spent_date,
        )
        self.db.add(row)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("Invalid expense reference or constraint violation") from exc
        self.db.refresh(row)
        return self._to_domain(row)

    def update(self, expense: ExpenseEntry) -> ExpenseEntry:
        assert expense.id is not None
        row = self.db.get(ExpenseModel, expense.id)
        if row is None:
            raise NotFoundError("Expense not found")
        row.category_id = expense.category_id
        row.amount = expense.amount
        row.expense_date = expense.spent_date
        row.description = expense.note
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("Expense update violated database constraint") from exc
        self.db.refresh(row)
        return self._to_domain(row)

    def delete(self, user_id: int, expense_id: int) -> None:
        row = self.db.get(ExpenseModel, expense_id)
        if row is not None and row.user_id == user_id:
            self.db.delete(row)
            self.db.commit()

    def list_filtered(self, user_id: int, filters: ExpenseFilter) -> list[ExpenseEntry]:
        stmt = select(ExpenseModel).where(ExpenseModel.user_id == user_id)
        if filters.category_id is not None:
            stmt = stmt.where(ExpenseModel.category_id == filters.category_id)
        if filters.start_date is not None:
            stmt = stmt.where(ExpenseModel.expense_date >= filters.start_date)
        if filters.end_date is not None:
            stmt = stmt.where(ExpenseModel.expense_date <= filters.end_date)
        stmt = (
            stmt.order_by(ExpenseModel.expense_date.desc(), ExpenseModel.id.desc())
            .offset(filters.offset)
            .limit(filters.limit)
        )
        rows = self.db.scalars(stmt).all()
        return [self._to_domain(r) for r in rows]

    def sum_by_category(
        self, user_id: int, year: int, month: int
    ) -> list[tuple[str, Decimal]]:
        start_date, next_month_date = ReportService.month_date_bounds(year, month)
        total_expr = func.coalesce(func.sum(ExpenseModel.amount), Decimal("0.00"))
        stmt = (
            select(CategoryModel.name, total_expr)
            .select_from(ExpenseModel)
            .join(CategoryModel, ExpenseModel.category_id == CategoryModel.id)
            .where(
                ExpenseModel.user_id == user_id,
                ExpenseModel.expense_date >= start_date,
                ExpenseModel.expense_date < next_month_date,
            )
            .group_by(CategoryModel.id, CategoryModel.name)
        )
        result = self.db.execute(stmt).all()
        return [
            (cat_name, quantize_money(Decimal(str(raw_sum))))
            for cat_name, raw_sum in result
        ]