from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/expense_tracker"
    jwt_secret_key: str = "b056cd07b1c724ff5db8b46626055d5cb6bfd12c2d57a8a06f5995e6cddd42e9"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()