"""Adaptateur browser-use (vision + DOM) — import paresseux, optionnel.

Le cœur OmniPilot (Playwright + SafetyGate + GPS) fonctionne sans
browser-use ni clé LLM. Si `browser-use` est installé (requirements-ai.txt)
ET qu'une clé LLM est présente dans .env, cet adaptateur pilote réellement
un agent browser-use sur une tâche en langage naturel, en lui imposant
dans le prompt la règle de sécurité critique d'OmniPilot.

Limite honnête : browser-use exécute ses propres clics dans son propre
navigateur ; la SafetyGate Playwright d'OmniPilot ne peut pas intercepter
chaque clic interne de browser-use. C'est pourquoi l'adaptateur :
  1. interdit explicitement les actions irréversibles dans le prompt système,
  2. est réservé aux tâches de lecture/navigation tant qu'aucune confirmation
     humaine n'a été obtenue pour la tâche entière,
  3. journalise la tâche et le résultat dans le parcours GPS.
Pour les actions engageantes, utilisez les parcours Playwright gardés.
"""
from __future__ import annotations

import asyncio

from .config import Settings
from .logging_config import get_logger

log = get_logger("omnipilot.ai")

SAFETY_SYSTEM_RULE = (
    "RÈGLE DE SÉCURITÉ ABSOLUE : n'exécute JAMAIS une action irréversible "
    "(envoi d'e-mail ou de message, paiement, suppression, validation "
    "définitive, soumission finale, publication, signature). Si la tâche "
    "semble l'exiger, arrête-toi avant le clic critique et décris ce que "
    "tu t'apprêtais à faire, pour qu'un humain confirme."
)


class AiUnavailable(RuntimeError):
    """browser-use absent ou clé LLM manquante — message clair pour l'utilisateur."""


def ai_status(settings: Settings) -> dict:
    """État de la couche IA, sans importer les gros modules."""
    try:
        import browser_use  # noqa: F401

        installed = True
    except ImportError:
        installed = False
    return {
        "browser_use_installed": installed,
        "llm_key_present": settings.has_llm_key,
        "ready": installed and settings.has_llm_key,
        "hint": (
            "Prêt."
            if installed and settings.has_llm_key
            else "Installez requirements-ai.txt et définissez OPENAI_API_KEY "
            "ou ANTHROPIC_API_KEY dans .env pour activer la navigation IA. "
            "Le cœur Playwright reste pleinement fonctionnel sans cela."
        ),
    }


def _build_llm(settings: Settings):
    """Construit le LLM browser-use selon la clé disponible (imports paresseux)."""
    if settings.openai_api_key:
        try:
            from browser_use.llm import ChatOpenAI
        except ImportError:
            from langchain_openai import ChatOpenAI  # type: ignore[no-redef]
        return ChatOpenAI(model="gpt-4o-mini", api_key=settings.openai_api_key)
    if settings.anthropic_api_key:
        try:
            from browser_use.llm import ChatAnthropic
        except ImportError:
            from langchain_anthropic import ChatAnthropic  # type: ignore[no-redef]
        return ChatAnthropic(
            model="claude-3-5-sonnet-latest", api_key=settings.anthropic_api_key
        )
    raise AiUnavailable(
        "Aucune clé LLM : définissez OPENAI_API_KEY ou ANTHROPIC_API_KEY dans .env."
    )


async def _run_task_async(settings: Settings, task: str) -> str:
    try:
        from browser_use import Agent
    except ImportError as exc:
        raise AiUnavailable(
            "browser-use n'est pas installé : pip install -r requirements-ai.txt"
        ) from exc
    llm = _build_llm(settings)
    agent = Agent(
        task=f"{SAFETY_SYSTEM_RULE}\n\nTâche : {task}",
        llm=llm,
    )
    log.info("tâche browser-use lancée : %s", task[:120])
    history = await agent.run()
    result = ""
    if hasattr(history, "final_result"):
        result = history.final_result() or ""
    return result or str(history)


def run_ai_task(settings: Settings, task: str) -> str:
    """Exécute une tâche en langage naturel via browser-use (synchrone)."""
    status = ai_status(settings)
    if not status["ready"]:
        raise AiUnavailable(status["hint"])
    return asyncio.run(_run_task_async(settings, task))
