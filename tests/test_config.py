"""Configuration .env et statut de la couche IA sans clé ni browser-use."""
from omnipilot.ai_adapter import AiUnavailable, ai_status, run_ai_task
from omnipilot.config import Settings, load_settings

import pytest


def test_settings_from_env_file(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text(
        "OMNIPILOT_USERNAME=alice\n"
        "OMNIPILOT_PASSWORD=secret-test\n"
        "OMNIPILOT_HEADLESS=false\n"
        "OMNIPILOT_CRITICAL_KEYWORDS=archiver, clôturer\n",
        encoding="utf-8",
    )
    for var in ("OMNIPILOT_USERNAME", "OMNIPILOT_PASSWORD", "OMNIPILOT_HEADLESS",
                "OMNIPILOT_CRITICAL_KEYWORDS"):
        monkeypatch.delenv(var, raising=False)
    settings = load_settings(env)
    assert settings.username == "alice"
    assert settings.has_credentials
    assert settings.headless is False
    assert settings.extra_critical_keywords == ("archiver", "clôturer")
    # Le mot de passe ne fuit jamais dans la vue journalisable
    assert "secret-test" not in str(settings.redacted())


def test_ai_unavailable_without_key_or_package():
    settings = Settings()  # aucune clé LLM
    status = ai_status(settings)
    assert status["llm_key_present"] is False
    assert status["ready"] is False
    with pytest.raises(AiUnavailable):
        run_ai_task(settings, "ouvre example.com et lis le titre")
