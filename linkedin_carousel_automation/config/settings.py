"""Central configuration for the LinkedIn Carousel Automation system."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (3 levels up from config/settings.py)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(dotenv_path=_PROJECT_ROOT / ".env")

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def setup_logging(level: int = logging.INFO) -> None:
    """Initialize process-wide logging in a consistent format."""
    logging.basicConfig(level=level, format=LOG_FORMAT, force=True)


def _read_env(name: str, required: bool = True, default: str = "") -> str:
    """Read an environment variable with optional required validation."""
    value = os.getenv(name, default).strip()
    if required and not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    # --- AI / LLM ---
    gemini_api_key: str

    # --- Email ---
    email_host: str
    email_port: int
    email_user: str
    email_password: str
    owner_email: str

    # --- LinkedIn ---
    linkedin_access_token: str
    linkedin_org_urn: str  # e.g. urn:li:organization:123456

    # --- Campaign ---
    niche: str
    campaign_days: int
    generation_time: str      # HH:MM (24h)  e.g. "08:00"
    posting_time: str         # HH:MM (24h)  e.g. "10:00"
    slides_per_carousel: int  # 3–5

    # --- Model ---
    gemini_model: str

    # --- Server ---
    server_host: str
    server_port: int
    server_base_url: str

    # --- Slide Design ---
    slide_template: str  # "minimal", "dark", or "educational"
    slide_width: int
    slide_height: int


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache validated runtime settings."""
    slides = int(_read_env("SLIDES_PER_CAROUSEL", required=False, default="5"))
    if slides < 3:
        slides = 3
    elif slides > 5:
        slides = 5

    server_host = _read_env("SERVER_HOST", required=False, default="127.0.0.1")
    server_port = int(_read_env("SERVER_PORT", required=False, default="8000"))
    server_base_url = _read_env(
        "SERVER_BASE_URL", required=False,
        default=f"http://{server_host}:{server_port}"
    )

    return Settings(
        gemini_api_key=_read_env("GEMINI_API_KEY"),
        email_host=_read_env("EMAIL_HOST"),
        email_port=int(_read_env("EMAIL_PORT")),
        email_user=_read_env("EMAIL_USER"),
        email_password=_read_env("EMAIL_PASSWORD"),
        owner_email=_read_env("OWNER_EMAIL"),
        linkedin_access_token=_read_env("LINKEDIN_ACCESS_TOKEN"),
        linkedin_org_urn=_read_env("LINKEDIN_ORG_URN"),
        niche=_read_env("NICHE", required=False, default="Data Analytics"),
        campaign_days=int(_read_env("CAMPAIGN_DAYS", required=False, default="30")),
        generation_time=_read_env("GENERATION_TIME", required=False, default="08:00"),
        posting_time=_read_env("POSTING_TIME", required=False, default="10:00"),
        slides_per_carousel=slides,
        gemini_model=_read_env("GEMINI_MODEL", required=False, default="gemini-2.5-flash"),
        server_host=server_host,
        server_port=server_port,
        server_base_url=server_base_url,
        slide_template=_read_env("SLIDE_TEMPLATE", required=False, default="dark"),
        slide_width=int(_read_env("SLIDE_WIDTH", required=False, default="2560")),
        slide_height=int(_read_env("SLIDE_HEIGHT", required=False, default="1440")),
    )
