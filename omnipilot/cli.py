"""Interface en ligne de commande OmniPilot.

Exemples :
    python -m omnipilot.cli demo                 # démo SauceDemo (confirmation terminal)
    python -m omnipilot.cli demo --deny-critical # démo non interactive, critique bloqué
    python -m omnipilot.cli visit https://example.com
    python -m omnipilot.cli guides list
    python -m omnipilot.cli guides show 1
    python -m omnipilot.cli ai-status
    python -m omnipilot.cli serve --port 8000
"""
from __future__ import annotations

import argparse
import json
import sys

from .agent import Agent
from .ai_adapter import AiUnavailable, ai_status, run_ai_task
from .config import load_settings
from .database import Repository
from .safety import DenyAllConfirmation, TerminalConfirmation


def _agent(deny_critical: bool) -> tuple[Agent, Repository]:
    settings = load_settings()
    repo = Repository(settings.database_path)
    provider = DenyAllConfirmation() if deny_critical else TerminalConfirmation()
    return Agent(settings, repo, provider), repo


def _print_result(result) -> int:
    print(f"\nParcours #{result.run_id} : {result.status}")
    print(result.summary)
    for i, step in enumerate(result.steps, start=1):
        print(f"  {i}. [{step.action}] {step.label}")
    if result.guide_id:
        print(f"\nGuide GPS enregistré : id={result.guide_id} "
              f"(python -m omnipilot.cli guides show {result.guide_id})")
    return 0 if result.status in {"success", "blocked"} else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="omnipilot",
        description="OmniPilot Support Agent — par Venoth RAJASEKARAN",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("demo", help="Parcours démo SauceDemo")
    p_demo.add_argument("--deny-critical", action="store_true",
                        help="Bloquer automatiquement l'action critique (non interactif)")

    p_visit = sub.add_parser("visit", help="Visiter une URL et générer un guide")
    p_visit.add_argument("url")
    p_visit.add_argument("--deny-critical", action="store_true")

    p_guides = sub.add_parser("guides", help="Consulter les guides GPS")
    guides_sub = p_guides.add_subparsers(dest="guides_command", required=True)
    guides_sub.add_parser("list")
    p_show = guides_sub.add_parser("show")
    p_show.add_argument("guide_id", type=int)
    p_show.add_argument("--json", action="store_true", help="Sortie JSON structurée")

    sub.add_parser("ai-status", help="État de la couche browser-use / LLM")

    p_ai = sub.add_parser("ai-task", help="Tâche en langage naturel via browser-use")
    p_ai.add_argument("task")

    p_serve = sub.add_parser("serve", help="Lancer l'interface web")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    settings = load_settings()

    if args.command == "demo":
        agent, _ = _agent(args.deny_critical)
        return _print_result(agent.run_saucedemo_demo())

    if args.command == "visit":
        agent, _ = _agent(args.deny_critical)
        return _print_result(agent.run_visit(args.url))

    if args.command == "guides":
        repo = Repository(settings.database_path)
        if args.guides_command == "list":
            guides = repo.list_guides()
            if not guides:
                print("Aucun guide enregistré. Lancez d'abord : python -m omnipilot.cli demo")
            for g in guides:
                print(f"#{g['id']}  (parcours {g['run_id']})  {g['title']}  — {g['created_at']}")
            return 0
        guide = repo.get_guide(args.guide_id)
        if guide is None:
            print(f"Guide {args.guide_id} introuvable.", file=sys.stderr)
            return 1
        print(json.dumps(guide["payload"], ensure_ascii=False, indent=2)
              if args.json else guide["markdown"])
        return 0

    if args.command == "ai-status":
        print(json.dumps(ai_status(settings), ensure_ascii=False, indent=2))
        return 0

    if args.command == "ai-task":
        try:
            print(run_ai_task(settings, args.task))
            return 0
        except AiUnavailable as exc:
            print(f"Couche IA indisponible : {exc}", file=sys.stderr)
            return 2

    if args.command == "serve":
        import uvicorn

        uvicorn.run("omnipilot.api:app", host=args.host, port=args.port)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
