"""Application configuration and workspace-local data directory helpers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
XDG_DATA_HOME = DATA_DIR / "share"
XDG_CONFIG_HOME = DATA_DIR / "config"
XDG_CACHE_HOME = DATA_DIR / "cache"
ARGOS_PACKAGES_DIR = XDG_DATA_HOME / "argos-translate" / "packages"
LOCALAPPDATA_DIR = DATA_DIR / "localappdata"


def configure_workspace_data_env() -> dict[str, Path]:
    """Ensure Argos Translate, LibreTranslate, and MiniSBD store data inside the project."""
    paths = {
        "data_dir": DATA_DIR,
        "xdg_data_home": XDG_DATA_HOME,
        "xdg_config_home": XDG_CONFIG_HOME,
        "xdg_cache_home": XDG_CACHE_HOME,
        "argos_packages_dir": ARGOS_PACKAGES_DIR,
        "localappdata": LOCALAPPDATA_DIR,
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)

    os.environ["XDG_DATA_HOME"] = str(XDG_DATA_HOME)
    os.environ["XDG_CONFIG_HOME"] = str(XDG_CONFIG_HOME)
    os.environ["XDG_CACHE_HOME"] = str(XDG_CACHE_HOME)
    os.environ["ARGOS_PACKAGES_DIR"] = str(ARGOS_PACKAGES_DIR)
    os.environ["LOCALAPPDATA"] = str(LOCALAPPDATA_DIR)
    return paths


@dataclass(frozen=True)
class AppConfig:
    """Runtime settings for the LibreTranslate server and Streamlit client."""

    libretranslate_url: str
    libretranslate_host: str
    libretranslate_port: int
    libretranslate_load_only: str
    libretranslate_api_key: str
    request_timeout_seconds: float
    streamlit_port: int


def load_config() -> AppConfig:
    """Load configuration from .env (if present) and environment variables."""
    load_dotenv(PROJECT_ROOT / ".env", override=False)

    raw_url = os.getenv("LIBRETRANSLATE_URL", "http://localhost:5000").strip()
    url = raw_url.rstrip("/") or "http://localhost:5000"

    host = os.getenv("LIBRETRANSLATE_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = _parse_int(os.getenv("LIBRETRANSLATE_PORT"), default=5000)
    load_only = os.getenv("LIBRETRANSLATE_LOAD_ONLY", "en,hi").strip() or "en,hi"
    api_key = os.getenv("LIBRETRANSLATE_API_KEY", "").strip()
    timeout = _parse_float(os.getenv("REQUEST_TIMEOUT_SECONDS"), default=30.0)
    streamlit_port = _parse_int(os.getenv("STREAMLIT_PORT"), default=8501)

    return AppConfig(
        libretranslate_url=url,
        libretranslate_host=host,
        libretranslate_port=port,
        libretranslate_load_only=load_only,
        libretranslate_api_key=api_key,
        request_timeout_seconds=timeout,
        streamlit_port=streamlit_port,
    )


def _parse_int(value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        parsed = int(value.strip())
        return parsed if parsed > 0 else default
    except ValueError:
        return default


def _parse_float(value: str | None, default: float) -> float:
    if value is None:
        return default
    try:
        parsed = float(value.strip())
        return parsed if parsed > 0 else default
    except ValueError:
        return default
