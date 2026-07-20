import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR/'instance'/'law_firm.db'}").replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR/"instance"/"uploads"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    AUTO_INIT_DB = os.getenv("AUTO_INIT_DB", "true").lower() == "true"
    ENV_NAME = os.getenv("APP_ENV", "development")
    DEBUG = False
    AI_PROVIDER = os.getenv("AI_PROVIDER", "mock")
    STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local")
    DRIVE_PROVIDER = os.getenv("DRIVE_PROVIDER", "mock")
    EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "mock")

class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
