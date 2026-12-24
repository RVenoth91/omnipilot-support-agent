"""Configuration centralisée, lue depuis l'environnement / le fichier .env.

Aucun secret n'est codé en dur : les identifiants viennent exclusivement
des variables d'environnement (voir .env.example).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "oui", "on"}


@dataclass(frozen=True)
class Settings:
    """Réglages de l'agent, immuables après chargement."""

    target_url: str = "https://www.saucedemo.com"
    username: str = ""
    password: str = ""
    headless: bool = True
    dry_run: bool = False
    database_path: Path = PROJECT_ROOT / "data" / "omnipilot.db"
    session_path: Path = PROJECT_ROOT / "data" / "session_state.json"
    screenshot_dir: Path = PROJECT_ROOT / "data" / "screenshots"
    confirmation_timeout_s: float = 300.0
    extra_critical_keywords: tuple[str, ...] = field(default_factory=tuple)
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    proxy_url: str = ""  # OMNIPILOT_PROXY, sinon HTTPS_PROXY/http_proxy de l'OS

    @property
    def has_credentials(self) -> bool:
        return bool(self.username and self.password)

    @property
    def has_llm_key(self) -> bool:
        return bool(self.openai_api_key or self.anthropic_api_key)

    def redacted(self) -> dict:
        """Vue journalisable, sans aucun secret."""
        return {
            "target_url": self.target_url,
            "username": self.username or "(non défini)",
            "password": "***" if self.password else "(non défini)",
            "headless": self.headless,
            "dry_run": self.dry_run,
            "database_path": str(self.database_path),
            "session_path": str(self.session_path),
            "has_llm_key": self.has_llm_key,
        }


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Charge .env (s'il existe) puis lit les variables OMNIPILOT_*."""
    load_dotenv(env_file or PROJECT_ROOT / ".env", override=False)

    def path_from_env(name: str, default: Path) -> Path:
        raw = os.getenv(name)
        if not raw:
            return default
        p = Path(raw).expanduser()
        return p if p.is_absolute() else PROJECT_ROOT / p

    keywords = tuple(
        k.strip().lower()
        for k in os.getenv("OMNIPILOT_CRITICAL_KEYWORDS", "").split(",")
        if k.strip()
    )
    return Settings(
        target_url=os.getenv("OMNIPILOT_TARGET_URL", "https://www.saucedemo.com").rstrip("/"),
        username=os.getenv("OMNIPILOT_USERNAME", ""),
        password=os.getenv("OMNIPILOT_PASSWORD", ""),
        headless=_as_bool(os.getenv("OMNIPILOT_HEADLESS"), True),
        dry_run=_as_bool(os.getenv("OMNIPILOT_DRY_RUN"), False),
        database_path=path_from_env("OMNIPILOT_DATABASE_PATH", PROJECT_ROOT / "data" / "omnipilot.db"),
        session_path=path_from_env("OMNIPILOT_SESSION_PATH", PROJECT_ROOT / "data" / "session_state.json"),
        screenshot_dir=path_from_env("OMNIPILOT_SCREENSHOT_DIR", PROJECT_ROOT / "data" / "screenshots"),
        confirmation_timeout_s=float(os.getenv("OMNIPILOT_CONFIRMATION_TIMEOUT_S", "300")),
        extra_critical_keywords=keywords,
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        proxy_url=(
            os.getenv("OMNIPILOT_PROXY")
            or os.getenv("HTTPS_PROXY")
            or os.getenv("https_proxy")
            or os.getenv("HTTP_PROXY")
            or os.getenv("http_proxy")
            or ""
        ),
    )
