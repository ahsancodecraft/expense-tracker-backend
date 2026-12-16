from datetime import date
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import CategoryModel, UserModel
from app.db.session import Base
from app.repositories.budget_repo import SqlAlchemyBudgetRepository
from app.repositories.expense_repo import (
    SqlAlchemyCategoryRepository,
    SqlAlchemyExpenseRepository,
)
from app.services.expense_service import ExpenseService
from app.services.report_service import ReportService


def test_sqlalchemy_repositories_and_monthly_aggregation(tmp_path):
    db_file = tmp_path / "test_phase5.db"
    engine = create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    with SessionLocal() as db:
        user = UserModel(email="dbtest@example.com", password_hash="hashed", currency="USD")
        db.add(user)
        db.commit()
        db.refresh(user)

        cat_repo = SqlAlchemyCategoryRepository(db)
        exp_repo = SqlAlchemyExpenseRepository(db)
        budget_repo = SqlAlchemyBudgetRepository(db)
        expense_service = ExpenseService(cat_repo, exp_repo)
        report_service = ReportService(exp_repo, budget_repo)

        food = expense_service.create_category(user.id, "Food")
        assert food.id is not None
        expense_service.create_expense(user.id, food.id, Decimal("10.10"), date(2026, 12, 1))
        expense_service.create_expense(user.id, food.id, Decimal("20.20"), date(2026, 12, 31))
        # Next month entry should not appear in December report
        expense_service.create_expense(user.id, food.id, Decimal("99.00"), date(2027, 1, 1))

        budget_repo.upsert(user.id, 2026, 12, Decimal("50.00"))
        report = report_service.generate_monthly_report(user.id, 2026, 12)

        assert report.total_spent == Decimal("30.30")
        assert report.budget_limit == Decimal("50.00")
        assert report.remaining_budget == Decimal("19.70")