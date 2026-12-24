"""Modèles de données partagés (étapes, parcours, guides)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Step:
    """Une action élémentaire d'un parcours, telle qu'enregistrée en base."""

    action: str                      # goto | fill | click | extract | blocked | info
    label: str                       # libellé humain, ex. « Bouton Checkout »
    breadcrumb: str = ""             # ex. « Panier > Checkout »
    url: str = ""
    selector: str = ""
    detail: str = ""
    screenshot: str = ""
    created_at: str = field(default_factory=utcnow_iso)
    id: int | None = None
    run_id: int | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "run_id": self.run_id,
            "action": self.action,
            "label": self.label,
            "breadcrumb": self.breadcrumb,
            "url": self.url,
            "selector": self.selector,
            "detail": self.detail,
            "screenshot": self.screenshot,
            "created_at": self.created_at,
        }
