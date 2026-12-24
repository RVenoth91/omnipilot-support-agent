#!/usr/bin/env python3
"""Démo de bout en bout sur le site local inclus (demo_site/).

Même parcours, mêmes sélecteurs et même compte public de démo que
SauceDemo : login via .env → catalogue → panier → formulaire checkout →
clic critique « Finish » bloqué sans confirmation → guide GPS en base.

À utiliser quand saucedemo.com est injoignable depuis le navigateur
(proxy d'entreprise, réseau filtré…). Le script SauceDemo reste
scripts/demo_saucedemo.py.

Usage :  python scripts/demo_local.py
"""
from __future__ import annotations

import functools
import http.server
import sys
import threading
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from omnipilot.agent import Agent
from omnipilot.config import PROJECT_ROOT, load_settings
from omnipilot.database import Repository
from omnipilot.safety import DenyAllConfirmation

PORT = 8765


def serve_demo_site() -> http.server.ThreadingHTTPServer:
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler,
        directory=str(PROJECT_ROOT / "demo_site"),
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main() -> int:
    server = serve_demo_site()
    try:
        settings = replace(
            load_settings(), target_url=f"http://127.0.0.1:{PORT}"
        )
        print("Configuration (secrets masqués) :", settings.redacted())
        repo = Repository(settings.database_path)
        agent = Agent(settings, repo, DenyAllConfirmation())
        result = agent.run_saucedemo_demo(demo_label="Démo locale OmniPilot")

        print(f"\nParcours #{result.run_id} : {result.status}")
        print(result.summary)
        for i, step in enumerate(result.steps, start=1):
            print(f"  {i}. [{step.action}] {step.label}")

        if result.guide_id:
            guide = repo.get_guide(result.guide_id)
            out = PROJECT_ROOT / "examples" / "demo-guide-local.md"
            out.parent.mkdir(exist_ok=True)
            out.write_text(guide["markdown"], encoding="utf-8")
            print(f"\nGuide GPS #{result.guide_id} enregistré en base "
                  f"({settings.database_path}) et exporté : {out}")
        return 0 if result.status in {"success", "blocked"} else 1
    finally:
        server.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
