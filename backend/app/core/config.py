"""Application configuration loaded from environment / .env."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Remote MySQL rthospital (user-specified). Tests override with SQLite.
    database_url: str = (
        "mysql+pymysql://root:password@localhost:3306/rthospital?charset=utf8mb4"
    )
    auto_create_tables: bool = True  # dev convenience; production uses Alembic

    # Auth (research §1: JWT bearer, 12h access token)
    jwt_secret: str = "dev-secret-change-in-production-0123456789"
    jwt_algorithm: str = "HS256"
    token_expire_minutes: int = 43200

    # Password policy (FR-014/015/016)
    password_min_length: int = 8
    max_login_attempts: int = 5
    lockout_minutes: int = 15

    # Seed (default system admin)
    default_admin_username: str = "admin"
    default_admin_password: str = "Admin12345"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
