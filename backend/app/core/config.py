from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App Info
    PROJECT_NAME: str
    BASE_URL: str
    API_V1_STR: str
    ENVIRONMENT: str = "development"
    
    # Ai Service
    CORE_AI_URL: str

    # Security
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    
    # Database
    POSTGRES_URL: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: str

    # Database connection pool (env-overridable; safe defaults above
    # SQLAlchemy's 5/10/30). Mitigation only — NOT a substitute for the
    # atomic, inline snapshot persistence that closes the accountability gap.
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30

    # Super Admins
    SUPER_ADMINS: str = ""
    
    # SSO Microsoft
    MICROSOFT_CLIENT_ID: str
    MICROSOFT_CLIENT_SECRET: str
    MICROSOFT_TENANT: str = "common"
    
    # CORS
    ORIGINS: list[str] = []

    # Shared uploads directory
    SHARED_UPLOADS_DIR: str = "/app/uploads"

    # Config
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()