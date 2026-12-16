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


def _register_and_login(client: TestClient, email: str, password: str = "StrongPass123") -> dict[str, str]:
    reg = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert reg.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_swagger_docs_live(client: TestClient):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    docs = client.get("/docs")
    assert docs.status_code == 200


def test_exact_decimal_addition_and_monthly_report_contract(client: TestClient):
    headers = _register_and_login(client, "ahsan@example.com")

    c1 = client.post("/api/v1/categories", json={"name": "Food"}, headers=headers)
    c2 = client.post("/api/v1/categories", json={"name": "Transport"}, headers=headers)
    assert c1.status_code == 201
    assert c2.status_code == 201

    e1 = client.post(
        "/api/v1/expenses",
        json={
            "category_id": c1.json()["id"],
            "amount": "10.10",
            "expense_date": "2026-12-05",
            "note": "Lunch",
        },
        headers=headers,
    )
    e2 = client.post(
        "/api/v1/expenses",
        json={
            "category_id": c2.json()["id"],
            "amount": "20.20",
            "expense_date": "2026-12-10",
            "note": "Fuel",
        },
        headers=headers,
    )
    assert e1.status_code == 201
    assert e2.status_code == 201

    budget = client.put(
        "/api/v1/budgets/2026/12",
        json={"limit_amount": "100.00"},
        headers=headers,
    )
    assert budget.status_code == 200

    report = client.get("/api/v1/reports/monthly?year=2026&month=12", headers=headers)
    assert report.status_code == 200
    body = report.json()
    assert body["total_spent"] == "30.30"
    assert body["budget_limit"] == "100.00"
    assert body["remaining_budget"] == "69.70"


def test_rejects_float_non_positive_amount_and_invalid_month(client: TestClient):
    headers = _register_and_login(client, "precision@example.com")
    cat = client.post("/api/v1/categories", json={"name": "Bills"}, headers=headers).json()

    zero_res = client.post(
        "/api/v1/expenses",
        json={"category_id": cat["id"], "amount": "0.00", "expense_date": "2026-12-01"},
        headers=headers,
    )
    assert zero_res.status_code == 422

    float_res = client.post(
        "/api/v1/expenses",
        json={"category_id": cat["id"], "amount": 10.15, "expense_date": "2026-12-01"},
        headers=headers,
    )
    assert float_res.status_code == 422

    bad_month = client.get("/api/v1/reports/monthly?year=2026&month=13", headers=headers)
    assert bad_month.status_code == 422


def test_cross_user_category_injection_and_active_category_delete_blocked(client: TestClient):
    user_a = _register_and_login(client, "usera@example.com")
    user_b = _register_and_login(client, "userb@example.com")

    cat_a = client.post("/api/v1/categories", json={"name": "Housing"}, headers=user_a).json()

    forbidden = client.post(
        "/api/v1/expenses",
        json={"category_id": cat_a["id"], "amount": "50.00", "expense_date": "2026-12-03"},
        headers=user_b,
    )
    assert forbidden.status_code == 403

    created = client.post(
        "/api/v1/expenses",
        json={"category_id": cat_a["id"], "amount": "50.00", "expense_date": "2026-12-03"},
        headers=user_a,
    )
    assert created.status_code == 201

    delete_used = client.delete(f"/api/v1/categories/{cat_a['id']}", headers=user_a)
    assert delete_used.status_code == 409