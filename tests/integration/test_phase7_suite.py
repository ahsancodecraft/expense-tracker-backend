from datetime import date
from decimal import Decimal
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.db.session import SessionLocal, get_db
from app.domain.expense import Category, ExpenseEntry, MonthlyBudget, quantize_money
from app.main import app


@pytest.fixture()
def pg_client():
    with SessionLocal() as db:
        db.execute(
            text("TRUNCATE TABLE expenses, monthly_budgets, categories, users RESTART IDENTITY CASCADE;")
        )
        db.commit()

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def _auth_headers(client: TestClient, email: str, password: str = "PassWord123") -> dict[str, str]:
    reg = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert reg.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_quantize_money_rounds_half_up_to_two_decimals():
    assert quantize_money(Decimal("12.345")) == Decimal("12.35")
    assert quantize_money(Decimal("12.344")) == Decimal("12.34")


def test_domain_expense_rejects_zero_and_negative_amounts():
    with pytest.raises(ValueError):
        ExpenseEntry(user_id=1, category_id=1, amount=Decimal("0.00"), spent_date=date(2026, 12, 1))
    with pytest.raises(ValueError):
        ExpenseEntry(user_id=1, category_id=1, amount=Decimal("-5.00"), spent_date=date(2026, 12, 1))


def test_domain_category_strips_blank_name():
    with pytest.raises(ValueError):
        Category(user_id=1, name="   ")


def test_domain_monthly_budget_validates_month_and_non_negative_limit():
    with pytest.raises(ValueError):
        MonthlyBudget(user_id=1, year=2026, month=0, limit_amount=Decimal("100.00"))
    with pytest.raises(ValueError):
        MonthlyBudget(user_id=1, year=2026, month=13, limit_amount=Decimal("100.00"))
    with pytest.raises(ValueError):
        MonthlyBudget(user_id=1, year=2026, month=12, limit_amount=Decimal("-1.00"))


def test_request_id_header_is_returned_on_responses(pg_client: TestClient):
    res = pg_client.get("/health", headers={"X-Request-ID": "req-phase7-001"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-ID") == "req-phase7-001"


def test_category_list_and_unused_delete_204(pg_client: TestClient):
    headers = _auth_headers(pg_client, "catdelete@example.com")
    created = pg_client.post("/api/v1/categories", json={"name": "Travel"}, headers=headers)
    assert created.status_code == 201
    cat_id = created.json()["id"]

    listed = pg_client.get("/api/v1/categories", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    deleted = pg_client.delete(f"/api/v1/categories/{cat_id}", headers=headers)
    assert deleted.status_code == 204

    after_delete = pg_client.get("/api/v1/categories", headers=headers)
    assert after_delete.json() == []


def test_expense_patch_and_delete_flow(pg_client: TestClient):
    headers = _auth_headers(pg_client, "crud@example.com")
    cat = pg_client.post("/api/v1/categories", json={"name": "Utilities"}, headers=headers).json()

    exp = pg_client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat["id"],
            "amount": "25.00",
            "expense_date": "2026-12-04",
            "note": "Initial",
        },
        headers=headers,
    ).json()

    patched = pg_client.patch(
        f"/api/v1/expenses/{exp['id']}",
        json={"amount": "35.50", "note": "Updated"},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["amount"] == "35.50"
    assert patched.json()["note"] == "Updated"

    deleted = pg_client.delete(f"/api/v1/expenses/{exp['id']}", headers=headers)
    assert deleted.status_code == 204


def test_expense_filters_by_date_range_and_pagination(pg_client: TestClient):
    headers = _auth_headers(pg_client, "filter@example.com")
    cat = pg_client.post("/api/v1/categories", json={"name": "Dining"}, headers=headers).json()

    for day, amt in [(1, "10.00"), (5, "20.00"), (12, "30.00"), (20, "40.00")]:
        r = pg_client.post(
            "/api/v1/expenses",
            json={
                "category_id": cat["id"],
                "amount": amt,
                "expense_date": f"2026-12-{day:02d}",
                "note": f"Day {day}",
            },
            headers=headers,
        )
        assert r.status_code == 201

    filtered = pg_client.get(
        "/api/v1/expenses?start_date=2026-12-05&end_date=2026-12-20&offset=1&limit=1",
        headers=headers,
    )
    assert filtered.status_code == 200
    items = filtered.json()
    assert len(items) == 1
    assert items[0]["amount"] == "30.00"


def test_budget_upsert_overwrites_existing_limit(pg_client: TestClient):
    headers = _auth_headers(pg_client, "budget@example.com")
    first = pg_client.put("/api/v1/budgets/2026/12", json={"limit_amount": "150.00"}, headers=headers)
    assert first.status_code == 200
    assert first.json()["limit_amount"] == "150.00"

    second = pg_client.put("/api/v1/budgets/2026/12", json={"limit_amount": "250.75"}, headers=headers)
    assert second.status_code == 200
    assert second.json()["limit_amount"] == "250.75"


def test_monthly_report_isolates_month_boundaries_and_over_budget(pg_client: TestClient):
    headers = _auth_headers(pg_client, "report@example.com")
    cat = pg_client.post("/api/v1/categories", json={"name": "Shopping"}, headers=headers).json()

    pg_client.post(
        "/api/v1/expenses",
        json={"category_id": cat["id"], "amount": "80.00", "expense_date": "2026-12-15"},
        headers=headers,
    )
    pg_client.post(
        "/api/v1/expenses",
        json={"category_id": cat["id"], "amount": "500.00", "expense_date": "2027-01-02"},
        headers=headers,
    )
    pg_client.put("/api/v1/budgets/2026/12", json={"limit_amount": "60.00"}, headers=headers)

    rep = pg_client.get("/api/v1/reports/monthly?year=2026&month=12", headers=headers)
    assert rep.status_code == 200
    data = rep.json()
    assert data["total_spent"] == "80.00"
    assert data["budget_limit"] == "60.00"
    assert data["remaining_budget"] == "-20.00"


def test_nonexistent_expense_and_category_return_404(pg_client: TestClient):
    headers = _auth_headers(pg_client, "notfound@example.com")
    assert pg_client.patch("/api/v1/expenses/999999", json={"note": "x"}, headers=headers).status_code == 404
    assert pg_client.delete("/api/v1/expenses/999999", headers=headers).status_code == 404
    assert pg_client.delete("/api/v1/categories/999999", headers=headers).status_code == 404


def test_duplicate_category_for_same_user_returns_409(pg_client: TestClient):
    headers = _auth_headers(pg_client, "dupcat@example.com")
    r1 = pg_client.post("/api/v1/categories", json={"name": "Health"}, headers=headers)
    assert r1.status_code == 201
    r2 = pg_client.post("/api/v1/categories", json={"name": "health"}, headers=headers)
    assert r2.status_code == 409


def test_negative_or_float_budget_limit_returns_422(pg_client: TestClient):
    headers = _auth_headers(pg_client, "badbudget@example.com")
    neg = pg_client.put("/api/v1/budgets/2026/12", json={"limit_amount": "-10.00"}, headers=headers)
    assert neg.status_code == 422
    flt = pg_client.put("/api/v1/budgets/2026/12", json={"limit_amount": 100.5}, headers=headers)
    assert flt.status_code == 422


def test_cross_user_expense_access_and_category_delete_return_403(pg_client: TestClient):
    h1 = _auth_headers(pg_client, "owner@example.com")
    h2 = _auth_headers(pg_client, "intruder@example.com")

    cat1 = pg_client.post("/api/v1/categories", json={"name": "Rent"}, headers=h1).json()
    exp1 = pg_client.post(
        "/api/v1/expenses",
        json={"category_id": cat1["id"], "amount": "900.00", "expense_date": "2026-12-01"},
        headers=h1,
    ).json()

    assert pg_client.delete(f"/api/v1/categories/{cat1['id']}", headers=h2).status_code == 403
    assert pg_client.delete(f"/api/v1/expenses/{exp1['id']}", headers=h2).status_code == 403


def test_expired_jwt_token_returns_401(pg_client: TestClient):
    from app.core.security import create_access_token

    expired = create_access_token(user_id=1, expires_minutes=-5)
    res = pg_client.get("/api/v1/categories", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401