import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:sua_senha_do_postgres@localhost:5432/jobhunter_db"
    OPENAI_API_KEY: str = ""
    ALIGNMENT_THRESHOLD: int = 75
    CV_OUTPUT_DIR: str = "./data/cvs"
    PLAYWRIGHT_USER_DATA_DIR: str = "./data/playwright_sessions"
    PLAYWRIGHT_HEADLESS: bool = False
    SECRET_KEY: str = "super_secret_session_key_jobhunter_ai"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

# Garantir que os diretórios necessários existam localmente
os.makedirs(settings.CV_OUTPUT_DIR, exist_ok=True)
os.makedirs(settings.PLAYWRIGHT_USER_DATA_DIR, exist_ok=True)
