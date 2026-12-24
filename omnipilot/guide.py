"""Mode GPS : génération du guide utilisateur étape par étape.

À partir des étapes enregistrées d'un parcours réussi, produit un guide
Markdown lisible par un humain (« Menu > Sous-menu > Bouton ») et un
payload JSON structuré pour l'API / l'UI.
"""
from __future__ import annotations

from .models import Step, utcnow_iso

_ACTION_VERBS = {
    "goto": "Ouvrez",
    "fill": "Remplissez",
    "click": "Cliquez sur",
    "extract": "Repérez",
    "blocked": "⛔ Action critique bloquée (confirmation requise) :",
    "info": "Note :",
}


def build_guide(title: str, target_url: str, steps: list[Step]) -> tuple[str, dict]:
    """Retourne (markdown, payload_json)."""
    generated_at = utcnow_iso()
    breadcrumbs = [s.breadcrumb for s in steps if s.breadcrumb]
    path_summary = " > ".join(dict.fromkeys(breadcrumbs)) if breadcrumbs else target_url

    lines: list[str] = [
        f"# 🧭 Guide GPS — {title}",
        "",
        f"- **Site :** {target_url}",
        f"- **Chemin :** {path_summary}",
        f"- **Généré le :** {generated_at}",
        f"- **Par :** OmniPilot Support Agent (Venoth RAJASEKARAN)",
        "",
        "## Étapes",
        "",
    ]
    payload_steps: list[dict] = []
    for index, step in enumerate(steps, start=1):
        verb = _ACTION_VERBS.get(step.action, step.action)
        lines.append(f"{index}. **{verb}** {step.label}")
        if step.breadcrumb:
            lines.append(f"   - Chemin : `{step.breadcrumb}`")
        if step.url:
            lines.append(f"   - Page : {step.url}")
        if step.detail:
            lines.append(f"   - Détail : {step.detail}")
        if step.screenshot:
            lines.append(f"   - Capture : `{step.screenshot}`")
        payload_steps.append({"index": index, **step.to_dict()})

    lines += [
        "",
        "---",
        "Guide généré automatiquement à partir d'un parcours réel de l'agent. "
        "Les actions critiques (envoi, paiement, suppression, validation définitive) "
        "ne sont jamais exécutées sans confirmation explicite.",
        "",
    ]
    payload = {
        "title": title,
        "target_url": target_url,
        "path_summary": path_summary,
        "generated_at": generated_at,
        "author": "Venoth RAJASEKARAN",
        "steps": payload_steps,
    }
    return "\n".join(lines), payload
