# Expense Tracker Backend

A FastAPI expense tracker backend using PostgreSQL, psycopg, SQLAlchemy, Alembic,
and JWT authentication. Pytest and GitHub Actions are used for testing and CI.

## API usage

Start the service and open `http://localhost:8000/docs` for the interactive API
reference. Use the registration and login endpoints shown there to create an
account and obtain a JWT. In Swagger UI, click **Authorize** and enter the
token; authenticated requests will then use it automatically.

## Configuration

Set these variables in the environment used to run the application. Keep local
values in an untracked `.env` file and never commit real credentials.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection string, for example `postgresql+psycopg://<user>:<password>@localhost:5432/expense_tracker`. |
| `SECRET_KEY` | Private key used to sign JWTs. Use a long, unique value in production. |
| `ALGORITHM` | JWT signing algorithm (commonly `HS256`). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime in minutes. |

Use the variable names expected by the application's settings if they differ.
Apply schema migrations with `alembic upgrade head` when required by the
deployment.

## Run locally with Docker Compose

With Docker and the Compose plugin installed, configure the environment values
above, then run:

```sh
docker compose up --build
```

Open `http://localhost:8000/docs` to explore the API. Stop the services with
`docker compose down`.

## Tests

Install the project's dependencies, configure a test database if required, and
run:

```sh
pytest
```

GitHub Actions runs the project's configured CI checks on pushes and pull
requests.

## Deploy to Render

1. Create a PostgreSQL database and a Web Service for this repository in Render.
2. Configure the Web Service's build and start commands for the project's
   dependency manifest and FastAPI application entry point. For example, a
   Python service commonly uses `pip install -r requirements.txt` to build and
   `uvicorn <module>:<app> --host 0.0.0.0 --port $PORT` to start; replace the
   placeholders with the actual application import path.
3. Add `DATABASE_URL`, `SECRET_KEY`, `ALGORITHM`, and
   `ACCESS_TOKEN_EXPIRE_MINUTES` as environment variables in Render. Use the
   database's internal connection URL where applicable, formatted for psycopg.
4. Ensure migrations run with `alembic upgrade head` before serving traffic,
   either as a pre-deploy command or as part of the deployment process.
5. Deploy and open the service's `/docs` route to verify the API.
# Expense Tracker Backend API

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Alembic](https://img.shields.io/badge/Alembic-Migrations-6BA81E?logo=python&logoColor=white)](https://alembic.sqlalchemy.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![Render](https://img.shields.io/badge/Render-Live-46E3B7?logo=render&logoColor=black)](https://expense-tracker-api-0pgf.onrender.com)

Production-oriented FastAPI backend for personal expense tracking, category management, monthly budget upserts, monthly spending reports, JWT authentication, strict per-user data isolation, exact `Decimal` / `NUMERIC` arithmetic, automated Pytest suites, GitHub Actions CI, Docker Compose orchestration, and live Render cloud deployment.

---

## Live Deployment & Quick Links

| Resource | URL | Purpose |
| :--- | :--- | :--- |
| **Render Base URL** | `https://expense-tracker-api-0pgf.onrender.com` | Live cloud API root |
| **Health Check** | `https://expense-tracker-api-0pgf.onrender.com/health` | Service & health status verification |
| **Interactive API Docs (Swagger UI)** | `https://expense-tracker-api-0pgf.onrender.com/docs` | OpenAPI schema & live endpoint testing |
| **GitHub Repository** | `https://github.com/ahsancodecraft/expense-tracker-backend` | Source code, Alembic migrations & CI workflow |

> **Note on Render Free Tier:** Idle free instances may spin down after inactivity, causing the first request after a pause to take up to ~50 seconds.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Project Explanation & Architecture](#project-explanation--architecture)
3. [Technology Stack & Installed Packages](#technology-stack--installed-packages)
4. [Folder Structure](#folder-structure)
5. [Complete Codebase](#complete-codebase)
6. [Project Clone & Local Setup Guide](#project-clone--local-setup-guide)
7. [Docker Compose & Port Configuration](#docker-compose--port-configuration)
8. [Render Cloud Deployment Guide](#render-cloud-deployment-guide)
9. [Testing, CI & API Verification](#testing-ci--api-verification)
10. [5-Minute Demo Walkthrough](#5-minute-demo-walkthrough)

---

## Project Overview

The **Expense Tracker Backend API** enables authenticated users to register, log in with JWT tokens, manage personal expense categories, record/update/delete expenses, upsert monthly budgets, and fetch monthly spending reports while keeping every user's data isolated.

### Core Capabilities
* **Authentication & Security:** Password hashing with `bcrypt` and stateless Bearer token authentication using `PyJWT`.
* **Data Isolation:** Every query for categories, expenses, budgets, and monthly reports is scoped to the authenticated `user_id`.
* **Financial Precision:** Monetary amounts are handled with Python `Decimal` and stored as PostgreSQL `NUMERIC` values to avoid floating-point rounding drift.
* **Schema & Migrations:** Version-controlled database migrations managed via `Alembic` (`alembic upgrade head`).
* **Quality Assurance & Delivery:** Automated unit, integration, and API tests run in `pytest`, enforced via GitHub Actions on PostgreSQL, containerized with `Docker` / `Docker Compose`, and hosted on `Render`.

---

## Project Explanation & Architecture

The codebase follows a layered separation of concerns so business validation, database persistence, and HTTP transport remain cleanly decoupled:

```text
Client (Swagger UI / Postman / HTTP Client)
                │
                ▼
      FastAPI Routers (app/api)
                │
                ▼
     Domain & Service Layer (app/services, app/domain)
       ├── Decimal & business rule validation
       └── User ownership & data isolation checks
                │
                ▼
     ORM & Migrations (SQLAlchemy + Alembic + psycopg)
                │
                ▼
    PostgreSQL 16 Database (Users, Categories, Expenses, Budgets)
```

### Key Domain & Execution Rules
* **Explicit Business Rules:** Amounts must be positive `Decimal` values; category ownership and valid dates (`expense_date`) are enforced on expense creation.
* **Database Driver:** Uses SQLAlchemy with the `postgresql+psycopg` driver for reliable PostgreSQL 16 connectivity.
* **Startup Migration Flow:** Container startup executes `alembic upgrade head` prior to launching `uvicorn app.main:app`, ensuring schema parity before accepting traffic.

---

## Technology Stack & Installed Packages

### Core Stack
* **Runtime & Framework:** ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-Web%20API-009688?logo=fastapi&logoColor=white)
* **Database & ORM:** ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white) ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?logo=sqlalchemy&logoColor=white) ![Alembic](https://img.shields.io/badge/Alembic-DDL-6BA81E?logo=python&logoColor=white)
* **Auth & Validation:** `bcrypt`, `PyJWT`, `pydantic`, `pydantic-settings`
* **DevOps & Cloud:** ![Docker](https://img.shields.io/badge/Docker-Container-2496ED?logo=docker&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?logo=githubactions&logoColor=white) ![Render](https://img.shields.io/badge/Render-Hosting-46E3B7?logo=render&logoColor=black)

### `requirements.txt`

```text
fastapi
uvicorn[standard]
pydantic[email]
pydantic-settings
sqlalchemy
alembic
psycopg[binary]
bcrypt
PyJWT
httpx
pytest
```

---

## Folder Structure

```text
expense_tracker_backend/
├── .github/
│   └── workflows/
│       └── ci.yml
├── alembic/
│   ├── versions/
│   │   └── 64923476aecd_create_users_categories_expenses_.py
│   └── env.py
├── app/
│   ├── api/
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── docs/
├── tests/
│   ├── api/
│   ├── integration/
│   │   ├── test_db_persistence.py
│   │   └── test_phase7_suite.py
│   └── unit/
│       ├── test_domain.py
│       ├── test_expense_service.py
│       └── test_report_service.py
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── postman_collection.json
├── pyproject.toml
├── README.md
└── requirements.txt
```

---

## Complete Codebase

Below are the key infrastructure, configuration, container, CI, and Postman collection files used in this project.

### `Dockerfile`

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && if [ -s requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
COPY pyproject.toml ./pyproject.toml

RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

### `docker-compose.yml`

```yaml
services:
  db:
    image: postgres:16-alpine
    container_name: expense_tracker_db
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
      POSTGRES_DB: expense_tracker
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d expense_tracker"]
      interval: 5s
      timeout: 5s
      retries: 10

  api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: expense_tracker_api
    environment:
      DATABASE_URL: postgresql+psycopg://postgres:password@db:5432/expense_tracker
      JWT_SECRET_KEY: change-this-secret-key-at-least-32-bytes-long-for-hs256
      JWT_ALGORITHM: HS256
      ACCESS_TOKEN_EXPIRE_MINUTES: "60"
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

volumes:
  pgdata:
```

### `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: password
          POSTGRES_DB: expense_tracker_test
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          if [ -s requirements.txt ]; then pip install -r requirements.txt; fi
      - name: Run migrations and pytest
        env:
          DATABASE_URL: postgresql+psycopg://postgres:password@localhost:5432/expense_tracker_test
          JWT_SECRET_KEY: ci-test-secret-key-at-least-32-bytes-long
          JWT_ALGORITHM: HS256
          ACCESS_TOKEN_EXPIRE_MINUTES: "60"
        run: |
          alembic upgrade head
          pytest -v
```

### `postman_collection.json`

```json
{
  "info": {
    "name": "Expense Tracker Backend API",
    "schema": "[https://schema.getpostman.com/json/collection/v2.1.0/collection.json](https://schema.getpostman.com/json/collection/v2.1.0/collection.json)"
  },
  "variable": [
    {
      "key": "base_url",
      "value": "[https://expense-tracker-api-0pgf.onrender.com](https://expense-tracker-api-0pgf.onrender.com)"
    },
    {
      "key": "access_token",
      "value": ""
    },
    {
      "key": "category_id",
      "value": "1"
    },
    {
      "key": "expense_id",
      "value": "1"
    },
    {
      "key": "year",
      "value": "2026"
    },
    {
      "key": "month",
      "value": "12"
    }
  ],
  "item": [
    {
      "name": "Health Check",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "{{base_url}}/health",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "health"
          ]
        }
      }
    },
    {
      "name": "Register User",
      "request": {
        "method": "POST",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"email\": \"demo@example.com\",\n  \"password\": \"StrongPass123!\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/auth/register",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "auth",
            "register"
          ]
        }
      }
    },
    {
      "name": "Login User",
      "event": [
        {
          "listen": "test",
          "script": {
            "exec": [
              "const data = pm.response.json();",
              "if (data.access_token) {",
              "  pm.collectionVariables.set('access_token', data.access_token);",
              "}"
            ],
            "type": "text/javascript"
          }
        }
      ],
      "request": {
        "method": "POST",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"email\": \"demo@example.com\",\n  \"password\": \"StrongPass123!\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/auth/login",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "auth",
            "login"
          ]
        }
      }
    },
    {
      "name": "Create Category",
      "event": [
        {
          "listen": "test",
          "script": {
            "exec": [
              "const data = pm.response.json();",
              "if (data.id) {",
              "  pm.collectionVariables.set('category_id', String(data.id));",
              "}"
            ],
            "type": "text/javascript"
          }
        }
      ],
      "request": {
        "method": "POST",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          },
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"name\": \"Groceries\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/categories",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "categories"
          ]
        }
      }
    },
    {
      "name": "List Categories",
      "request": {
        "method": "GET",
        "header": [
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "url": {
          "raw": "{{base_url}}/api/v1/categories",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "categories"
          ]
        }
      }
    },
    {
      "name": "Delete Category",
      "request": {
        "method": "DELETE",
        "header": [
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "url": {
          "raw": "{{base_url}}/api/v1/categories/{{category_id}}",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "categories",
            "{{category_id}}"
          ]
        }
      }
    },
    {
      "name": "Create Expense",
      "event": [
        {
          "listen": "test",
          "script": {
            "exec": [
              "const data = pm.response.json();",
              "if (data.id) {",
              "  pm.collectionVariables.set('expense_id', String(data.id));",
              "}"
            ],
            "type": "text/javascript"
          }
        }
      ],
      "request": {
        "method": "POST",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          },
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"amount\": \"24.50\",\n  \"description\": \"Weekly groceries\",\n  \"category_id\": 1,\n  \"expense_date\": \"2026-12-16\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/expenses",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "expenses"
          ]
        }
      }
    },
    {
      "name": "List Expenses",
      "request": {
        "method": "GET",
        "header": [
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "url": {
          "raw": "{{base_url}}/api/v1/expenses",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "expenses"
          ]
        }
      }
    },
    {
      "name": "Update Expense",
      "request": {
        "method": "PATCH",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          },
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"amount\": \"29.99\",\n  \"description\": \"Updated groceries\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/expenses/{{expense_id}}",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "expenses",
            "{{expense_id}}"
          ]
        }
      }
    },
    {
      "name": "Delete Expense",
      "request": {
        "method": "DELETE",
        "header": [
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "url": {
          "raw": "{{base_url}}/api/v1/expenses/{{expense_id}}",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "expenses",
            "{{expense_id}}"
          ]
        }
      }
    },
    {
      "name": "Upsert Monthly Budget",
      "request": {
        "method": "PUT",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          },
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"amount\": \"1500.00\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/budgets/{{year}}/{{month}}",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "budgets",
            "{{year}}",
            "{{month}}"
          ]
        }
      }
    },
    {
      "name": "Get Monthly Report",
      "request": {
        "method": "GET",
        "header": [
          {
            "key": "Authorization",
            "value": "Bearer {{access_token}}"
          }
        ],
        "url": {
          "raw": "{{base_url}}/api/v1/reports/monthly?year={{year}}&month={{month}}",
          "host": [
            "{{base_url}}"
          ],
          "path": [
            "api",
            "v1",
            "reports",
            "monthly"
          ],
          "query": [
            {
              "key": "year",
              "value": "{{year}}"
            },
            {
              "key": "month",
              "value": "{{month}}"
            }
          ]
        }
      }
    }
  ]
}
```

---

## Project Clone & Local Setup Guide

```powershell
git clone [https://github.com/ahsancodecraft/expense-tracker-backend.git](https://github.com/ahsancodecraft/expense-tracker-backend.git)
cd expense-tracker-backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

Set environment variables in `.env` (do not commit `.env` to Git):

```env
DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5433/expense_tracker
JWT_SECRET_KEY=replace-with-a-strong-random-secret-key-min-32-chars
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Run migrations and start the development server:

```powershell
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

---

## Docker Compose & Port Configuration

* **Internal Container Network:** `api` connects to PostgreSQL using service hostname `db` on internal port `5432` (`@db:5432`).
* **Host Port Mappings:**
  * Host `8000` -> Container `8000` (`api`)
  * Host `5433` -> Container `5432` (`db`) — avoids clashing with a default local PostgreSQL instance on `5432`, and can be changed (e.g., `5434:5432`) or the conflicting service stopped if port `5433` is already in use.
* **Persistent Storage:** Named volume `pgdata` persists PostgreSQL data across restarts (`docker compose down -v` resets the volume).

```powershell
docker compose up --build -d
docker compose ps
curl.exe [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
```

---

## Render Cloud Deployment Guide

1. **PostgreSQL Instance:** Create a PostgreSQL database on Render in your chosen region and copy its **Internal Database URL** (use `postgresql+psycopg://` for SQLAlchemy).
2. **Web Service:** Create a new Render Web Service connected to `ahsancodecraft/expense-tracker-backend` on branch `main` with runtime set to **Docker**.
3. **Environment Variables:** Configure `DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM=HS256`, and `ACCESS_TOKEN_EXPIRE_MINUTES=60`.
4. **Deploy & Verify:** Render builds `Dockerfile`, runs `alembic upgrade head`, starts Uvicorn, and exposes the live service at `https://expense-tracker-api-0pgf.onrender.com`.

---

## Testing, CI & API Verification

Run the automated test suite locally:

```powershell
pytest -v
```

Verify live cloud endpoints:

```powershell
curl.exe -i [https://expense-tracker-api-0pgf.onrender.com/health](https://expense-tracker-api-0pgf.onrender.com/health)
```

Open interactive Swagger documentation in your browser:

```text
[https://expense-tracker-api-0pgf.onrender.com/docs](https://expense-tracker-api-0pgf.onrender.com/docs)
```

---

## 5-Minute Demo Walkthrough

1. **Open Swagger / Health (`0:00 - 1:00`):** Show `https://expense-tracker-api-0pgf.onrender.com/health` (`200 OK`) and `/docs`.
2. **Register & Login (`1:00 - 2:00`):** Call `/api/v1/auth/register` and `/api/v1/auth/login` in Postman or Swagger to obtain a JWT bearer token.
3. **Create Category, Expense & Budget (`2:00 - 3:15`):** Create a category, create an expense with `"amount": "24.50"` and `"expense_date": "2026-12-16"`, list `/api/v1/expenses`, and check monthly budget/report.
4. **Isolation & Test Suite (`3:15 - 4:15`):** Highlight per-user isolation and show `pytest -v` and `.github/workflows/ci.yml`.
5. **Docker & Render Summary (`4:15 - 5:00`):** Recap `Dockerfile`, `docker-compose.yml`, and live cloud hosting on Render.
