"""Interface web + API REST FastAPI.

- Lancer un parcours (thread de fond), suivre ses étapes par polling.
- Valider / refuser les actions critiques en attente (WebConfirmationManager).
- Consulter les guides GPS générés.
Les identifiants ne transitent jamais par l'API : ils viennent du .env serveur.
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .agent import Agent
from .ai_adapter import ai_status
from .config import Settings, load_settings
from .database import Repository
from .logging_config import get_logger
from .safety import WebConfirmationManager

log = get_logger("omnipilot.api")
STATIC_DIR = Path(__file__).resolve().parent / "static"


class RunRequest(BaseModel):
    workflow: Literal["saucedemo_demo", "visit"] = "saucedemo_demo"
    url: str | None = Field(default=None, description="URL pour le workflow 'visit'")
    dry_run: bool = False


class ConfirmationDecision(BaseModel):
    approved: bool


def create_app(
    settings: Settings | None = None,
    repository: Repository | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    repo = repository or Repository(settings.database_path)
    confirmations = WebConfirmationManager(timeout_s=settings.confirmation_timeout_s)

    app = FastAPI(
        title="OmniPilot Support Agent",
        description="Agent opérateur web autonome pour le support logiciel — "
        "par Venoth RAJASEKARAN.",
        version=__version__,
    )
    app.state.settings = settings
    app.state.repo = repo
    app.state.confirmations = confirmations
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    # -- pages ---------------------------------------------------------------
    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index() -> HTMLResponse:
        return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")

    # -- santé / état ----------------------------------------------------------
    @app.get("/api/health")
    def health() -> dict:
        return {
            "status": "ok",
            "version": __version__,
            "author": "Venoth RAJASEKARAN",
            "target_url": settings.target_url,
            "credentials_configured": settings.has_credentials,
            "ai": ai_status(settings),
        }

    # -- parcours ---------------------------------------------------------------
    @app.post("/api/runs", status_code=202)
    def start_run(request: RunRequest) -> dict:
        if request.workflow == "visit" and not request.url:
            raise HTTPException(422, "Le workflow 'visit' exige une URL.")
        run_settings = settings
        if request.dry_run != settings.dry_run:
            from dataclasses import replace

            run_settings = replace(settings, dry_run=request.dry_run)
        agent = Agent(run_settings, repo, confirmations)

        def _target() -> None:
            if request.workflow == "saucedemo_demo":
                agent.run_saucedemo_demo()
            else:
                agent.run_visit(request.url or "")

        thread = threading.Thread(target=_target, daemon=True, name="omnipilot-run")
        thread.start()
        log.info("parcours lancé via API : %s", request.workflow)
        return {"status": "started", "workflow": request.workflow}

    @app.get("/api/runs")
    def list_runs() -> list[dict]:
        return repo.list_runs()

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: int) -> dict:
        run = repo.get_run(run_id)
        if run is None:
            raise HTTPException(404, f"Parcours {run_id} introuvable.")
        run["steps"] = [s.to_dict() for s in repo.list_steps(run_id)]
        return run

    # -- confirmations critiques -------------------------------------------------
    @app.get("/api/confirmations/pending")
    def pending_confirmations() -> list[dict]:
        return confirmations.list_pending()

    @app.post("/api/confirmations/{confirmation_id}")
    def decide_confirmation(
        confirmation_id: str, decision: ConfirmationDecision
    ) -> dict:
        if not confirmations.resolve(confirmation_id, decision.approved):
            raise HTTPException(
                404, "Confirmation introuvable ou déjà résolue/expirée."
            )
        log.info(
            "confirmation %s %s via UI",
            confirmation_id,
            "accordée" if decision.approved else "refusée",
        )
        return {"id": confirmation_id, "approved": decision.approved}

    # -- guides GPS ----------------------------------------------------------------
    @app.get("/api/guides")
    def list_guides() -> list[dict]:
        return repo.list_guides()

    @app.get("/api/guides/{guide_id}")
    def get_guide(guide_id: int) -> dict:
        guide = repo.get_guide(guide_id)
        if guide is None:
            raise HTTPException(404, f"Guide {guide_id} introuvable.")
        return guide

    return app


app = create_app()
