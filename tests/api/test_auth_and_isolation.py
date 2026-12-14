from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.db.session import SessionLocal, get_db
from app.main import app


@pytest.fixture()
def client():
    with SessionLocal() as setup_db:
        setup_db.execute(
            text("TRUNCATE TABLE expenses, monthly_budgets, categories, users RESTART IDENTITY CASCADE;")
        )
        setup_db.commit()

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _register_and_login(client: TestClient, email: str, password: str = "SecretPass123") -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "currency": "USD"},
    )
    assert reg.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_duplicate_409_and_bad_login_401(client: TestClient):
    first = client.post(
        "/api/v1/auth/register",
        json={"email": "ahsan@example.com", "password": "Password123"},
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/v1/auth/register",
        json={"email": "AHSAN@example.com", "password": "Password123"},
    )
    assert duplicate.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "ahsan@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401


def test_missing_or_invalid_jwt_returns_401(client: TestClient):
    no_auth = client.get("/api/v1/categories")
    assert no_auth.status_code == 401

    bad_token = client.get(
        "/api/v1/categories",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert bad_token.status_code == 401


def test_strict_user_isolation_across_categories_expenses_budgets_and_reports(client: TestClient):
    user_a_headers = _register_and_login(client, "usera@example.com")
    user_b_headers = _register_and_login(client, "userb@example.com")

    cat_a = client.post(
        "/api/v1/categories",
        json={"name": "Groceries"},
        headers=user_a_headers,
    ).json()

    # User B should not see User A's category
    b_cats = client.get("/api/v1/categories", headers=user_b_headers)
    assert b_cats.status_code == 200
    assert b_cats.json() == []

    # User B cannot create an expense using User A's category_id (403 Forbidden)
    inject_exp = client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat_a["id"],
            "amount": "25.00",
            "expense_date": "2026-12-10",
            "note": "Unauthorized attempt",
        },
        headers=user_b_headers,
    )
    assert inject_exp.status_code == 403

    # User A creates expense and budget for Dec 2026
    exp_a = client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat_a["id"],
            "amount": "40.00",
            "expense_date": "2026-12-10",
            "note": "Weekly groceries",
        },
        headers=user_a_headers,
    ).json()
    assert exp_a["amount"] == "40.00"

    client.put(
        "/api/v1/budgets/2026/12",
        json={"limit_amount": "200.00"},
        headers=user_a_headers,
    )

    # User B cannot update or delete User A's expense (403 Forbidden)
    patch_b = client.patch(
        f"/api/v1/expenses/{exp_a['id']}",
        json={"amount": "1.00"},
        headers=user_b_headers,
    )
    assert patch_b.status_code == 403

    del_b = client.delete(f"/api/v1/expenses/{exp_a['id']}", headers=user_b_headers)
    assert del_b.status_code == 403

    # User B's monthly report for Dec 2026 must be completely isolated (0.00, no budget)
    report_b = client.get(
        "/api/v1/reports/monthly?year=2026&month=12",
        headers=user_b_headers,
    )
    assert report_b.status_code == 200
    assert report_b.json()["total_spent"] == "0.00"
    assert report_b.json()["by_category"] == []
    assert report_b.json()["budget_limit"] is None