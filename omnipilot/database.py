"""Persistance SQLite : parcours (runs), étapes (steps), guides GPS.

Création de schéma idempotente (CREATE TABLE IF NOT EXISTS) : aucune
migration externe nécessaire pour démarrer, et ré-exécutable sans risque.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from .models import Step, utcnow_iso

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow    TEXT NOT NULL,
    target_url  TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'running',  -- running|success|blocked|failed
    summary     TEXT NOT NULL DEFAULT '',
    started_at  TEXT NOT NULL,
    finished_at TEXT
);
CREATE TABLE IF NOT EXISTS steps (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id      INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    action      TEXT NOT NULL,
    label       TEXT NOT NULL,
    breadcrumb  TEXT NOT NULL DEFAULT '',
    url         TEXT NOT NULL DEFAULT '',
    selector    TEXT NOT NULL DEFAULT '',
    detail      TEXT NOT NULL DEFAULT '',
    screenshot  TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS guides (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id      INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    markdown    TEXT NOT NULL,
    payload     TEXT NOT NULL,  -- JSON structuré du guide
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_steps_run ON steps(run_id);
CREATE INDEX IF NOT EXISTS idx_guides_run ON guides(run_id);
"""


class Repository:
    """Accès thread-safe à la base (l'UI et l'agent partagent l'instance)."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # -- runs --------------------------------------------------------------
    def create_run(self, workflow: str, target_url: str) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO runs (workflow, target_url, status, started_at) "
                "VALUES (?, ?, 'running', ?)",
                (workflow, target_url, utcnow_iso()),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def finish_run(self, run_id: int, status: str, summary: str = "") -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE runs SET status = ?, summary = ?, finished_at = ? WHERE id = ?",
                (status, summary, utcnow_iso(), run_id),
            )
            self._conn.commit()

    def get_run(self, run_id: int) -> dict | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM runs WHERE id = ?", (run_id,)
            ).fetchone()
        return dict(row) if row else None

    def list_runs(self, limit: int = 50) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # -- steps -------------------------------------------------------------
    def add_step(self, run_id: int, step: Step) -> Step:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO steps (run_id, action, label, breadcrumb, url, "
                "selector, detail, screenshot, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    run_id, step.action, step.label, step.breadcrumb, step.url,
                    step.selector, step.detail, step.screenshot, step.created_at,
                ),
            )
            self._conn.commit()
            step.id = int(cur.lastrowid)
            step.run_id = run_id
            return step

    def list_steps(self, run_id: int) -> list[Step]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM steps WHERE run_id = ? ORDER BY id", (run_id,)
            ).fetchall()
        return [
            Step(
                id=r["id"], run_id=r["run_id"], action=r["action"],
                label=r["label"], breadcrumb=r["breadcrumb"], url=r["url"],
                selector=r["selector"], detail=r["detail"],
                screenshot=r["screenshot"], created_at=r["created_at"],
            )
            for r in rows
        ]

    # -- guides ------------------------------------------------------------
    def save_guide(self, run_id: int, title: str, markdown: str, payload: dict) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO guides (run_id, title, markdown, payload, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (run_id, title, markdown, json.dumps(payload, ensure_ascii=False), utcnow_iso()),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def list_guides(self, limit: int = 50) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, run_id, title, created_at FROM guides "
                "ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_guide(self, guide_id: int) -> dict | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM guides WHERE id = ?", (guide_id,)
            ).fetchone()
        if not row:
            return None
        guide = dict(row)
        guide["payload"] = json.loads(guide["payload"])
        return guide
