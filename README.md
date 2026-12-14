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
