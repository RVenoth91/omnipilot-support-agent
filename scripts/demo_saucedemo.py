#!/usr/bin/env python3
"""Démo de bout en bout sur https://www.saucedemo.com.

Prérequis : un fichier .env à la racine (copiez .env.example — les
identifiants SauceDemo y sont publics). Le clic critique final « Finish »
est bloqué automatiquement (mode non interactif), ce qui prouve la
sécurité ; le guide GPS généré est écrit dans examples/.

Usage :  python scripts/demo_saucedemo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from omnipilot.agent import Agent
from omnipilot.config import PROJECT_ROOT, load_settings
from omnipilot.database import Repository
from omnipilot.safety import DenyAllConfirmation


def main() -> int:
    settings = load_settings()
    print("Configuration (secrets masqués) :", settings.redacted())
    repo = Repository(settings.database_path)
    agent = Agent(settings, repo, DenyAllConfirmation())
    result = agent.run_saucedemo_demo()

    print(f"\nParcours #{result.run_id} : {result.status}")
    print(result.summary)
    for i, step in enumerate(result.steps, start=1):
        print(f"  {i}. [{step.action}] {step.label}")

    if result.guide_id:
        guide = repo.get_guide(result.guide_id)
        out = PROJECT_ROOT / "examples" / "demo-guide-saucedemo.md"
        out.parent.mkdir(exist_ok=True)
        out.write_text(guide["markdown"], encoding="utf-8")
        print(f"\nGuide GPS #{result.guide_id} enregistré en base "
              f"({settings.database_path}) et exporté : {out}")
    return 0 if result.status in {"success", "blocked"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
