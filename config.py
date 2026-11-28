"""
Deepstate Tech — Configuration loader.
Reads environment variables from .env (local) or Render's environment (prod).
Never hardcodes secrets.
"""
import os
from dotenv import load_dotenv

# Local dev only. On Render, env vars come from the dashboard.
load_dotenv()


class Config:
    """Base configuration shared across environments."""

    # ── Flask core ────────────────────────────────────
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV") == "production"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    # ── Supabase ──────────────────────────────────────
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "portfolio-media")

    # ── Company ───────────────────────────────────────
    COMPANY_NAME = "Deepstate Tech"
    COMPANY_DOMAIN = "deepstatetech.co.ke"
    CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "hello@deepstatetech.co.ke")

    # ── Uploads (Phase 7) ─────────────────────────────
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


def get_config():
    """Return the appropriate config class based on FLASK_ENV."""
    if os.environ.get("FLASK_ENV", "development").lower() == "production":
        return ProductionConfig
    return DevelopmentConfig