"""Sécurité critique : détection des actions irréversibles et confirmation.

Règle d'or : aucune action critique n'est exécutée sans confirmation
explicite. Il n'existe aucun contournement silencieux — en mode dry-run,
l'action est simulée et journalisée, jamais exécutée.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Callable, Protocol

from .logging_config import get_logger
from .models import utcnow_iso

log = get_logger("omnipilot.safety")

# Mots-clés (FR + EN) signalant une action irréversible ou engageante.
DEFAULT_CRITICAL_KEYWORDS: tuple[str, ...] = (
    # Envoi / soumission définitive
    "send", "envoyer", "envoi", "submit", "soumettre",
    "valider définitivement", "validation définitive", "confirm order",
    "confirmer la commande", "place order", "passer la commande",
    "finish", "terminer la commande", "finaliser",
    # Paiement
    "pay", "payer", "paiement", "payment", "acheter", "buy now",
    # Suppression / destruction
    "delete", "supprimer", "remove account", "effacer définitivement",
    "destroy", "détruire",
    # Engagement / signature
    "sign", "signer", "accept terms", "accepter les conditions",
    "subscribe", "s'abonner", "unsubscribe", "se désabonner",
    # Publication
    "publish", "publier", "post now",
)

# Mots qui, seuls, ne suffisent pas (trop courants) mais renforcent un signal.
WEAK_KEYWORDS: tuple[str, ...] = ("confirm", "confirmer", "valider", "validate", "ok")


@dataclass(frozen=True)
class ElementInfo:
    """Ce que l'on sait de l'élément avant de cliquer dessus."""

    text: str = ""
    aria_label: str = ""
    element_type: str = ""        # ex. submit, button, link
    form_action: str = ""
    url: str = ""
    selector: str = ""

    @property
    def haystack(self) -> str:
        return " ".join(
            [self.text, self.aria_label, self.form_action, self.url]
        ).lower()


@dataclass(frozen=True)
class SafetyAssessment:
    is_critical: bool
    risk_level: str               # none | medium | high
    reasons: tuple[str, ...] = ()

    def describe(self) -> str:
        if not self.is_critical:
            return "action non critique"
        return f"action critique ({self.risk_level}) : " + "; ".join(self.reasons)


class CriticalActionDetector:
    """Heuristiques explicites et auditables — pas de boîte noire."""

    def __init__(self, extra_keywords: tuple[str, ...] = ()) -> None:
        self.keywords = DEFAULT_CRITICAL_KEYWORDS + tuple(
            k.lower() for k in extra_keywords
        )

    def assess(self, element: ElementInfo) -> SafetyAssessment:
        reasons: list[str] = []
        haystack = element.haystack

        matched = [kw for kw in self.keywords if kw in haystack]
        for kw in matched:
            reasons.append(f"mot-clé critique « {kw} » détecté")

        if element.element_type.lower() == "submit" and matched:
            reasons.append("bouton de type submit dans un contexte critique")

        weak = [kw for kw in WEAK_KEYWORDS if kw in haystack]
        if weak and element.element_type.lower() == "submit" and not matched:
            reasons.append(
                f"bouton submit avec libellé d'engagement « {weak[0]} »"
            )

        if not reasons:
            return SafetyAssessment(False, "none", ())
        level = "high" if len(matched) >= 1 else "medium"
        return SafetyAssessment(True, level, tuple(reasons))


class CriticalActionDenied(Exception):
    """Levée quand une action critique n'a pas été confirmée."""


class ConfirmationProvider(Protocol):
    def confirm(self, element: ElementInfo, assessment: SafetyAssessment) -> bool:
        ...


class TerminalConfirmation:
    """Confirmation explicite dans le terminal (mode CLI)."""

    def __init__(self, input_fn: Callable[[str], str] = input) -> None:
        self._input = input_fn

    def confirm(self, element: ElementInfo, assessment: SafetyAssessment) -> bool:
        print("\n" + "=" * 72)
        print("⚠️  ACTION CRITIQUE / IRRÉVERSIBLE DÉTECTÉE")
        print(f"   Élément   : {element.text or element.aria_label or element.selector}")
        print(f"   Sélecteur : {element.selector}")
        print(f"   URL       : {element.url}")
        print(f"   Raisons   : {'; '.join(assessment.reasons)}")
        print("=" * 72)
        answer = self._input(
            "Tapez CONFIRMER (en majuscules) pour exécuter, "
            "tout autre texte pour annuler : "
        )
        approved = answer.strip() == "CONFIRMER"
        log.info(
            "confirmation terminale %s",
            "accordée" if approved else "refusée",
            extra={"extra_fields": {"selector": element.selector, "approved": approved}},
        )
        return approved


class DenyAllConfirmation:
    """Refuse tout — utile en démo, en test et en mode non interactif."""

    def confirm(self, element: ElementInfo, assessment: SafetyAssessment) -> bool:
        log.warning(
            "action critique bloquée (politique deny-all) : %s",
            element.text or element.selector,
        )
        return False


class CallbackConfirmation:
    """Confirmation déléguée à une fonction (tests, intégrations)."""

    def __init__(self, fn: Callable[[ElementInfo, SafetyAssessment], bool]) -> None:
        self._fn = fn

    def confirm(self, element: ElementInfo, assessment: SafetyAssessment) -> bool:
        return bool(self._fn(element, assessment))


@dataclass
class PendingConfirmation:
    id: str
    element: ElementInfo
    assessment: SafetyAssessment
    created_at: str = field(default_factory=utcnow_iso)
    _event: threading.Event = field(default_factory=threading.Event, repr=False)
    _approved: bool = False

    def resolve(self, approved: bool) -> None:
        self._approved = approved
        self._event.set()

    def wait(self, timeout_s: float) -> bool:
        """Attend la décision de l'UI ; timeout = refus (jamais d'accord tacite)."""
        if not self._event.wait(timeout_s):
            log.warning("confirmation %s expirée -> refus", self.id)
            return False
        return self._approved

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "text": self.element.text,
            "aria_label": self.element.aria_label,
            "selector": self.element.selector,
            "url": self.element.url,
            "risk_level": self.assessment.risk_level,
            "reasons": list(self.assessment.reasons),
            "created_at": self.created_at,
        }


class WebConfirmationManager:
    """File de confirmations en attente, résolues depuis l'interface web."""

    def __init__(self, timeout_s: float = 300.0) -> None:
        self.timeout_s = timeout_s
        self._pending: dict[str, PendingConfirmation] = {}
        self._lock = threading.Lock()

    # -- côté agent (thread du parcours) ---------------------------------
    def confirm(self, element: ElementInfo, assessment: SafetyAssessment) -> bool:
        pending = PendingConfirmation(
            id=uuid.uuid4().hex, element=element, assessment=assessment
        )
        with self._lock:
            self._pending[pending.id] = pending
        log.warning(
            "en attente de confirmation web : %s",
            element.text or element.selector,
            extra={"extra_fields": {"confirmation_id": pending.id}},
        )
        try:
            return pending.wait(self.timeout_s)
        finally:
            with self._lock:
                self._pending.pop(pending.id, None)

    # -- côté API web ------------------------------------------------------
    def list_pending(self) -> list[dict]:
        with self._lock:
            return [p.to_dict() for p in self._pending.values()]

    def resolve(self, confirmation_id: str, approved: bool) -> bool:
        with self._lock:
            pending = self._pending.get(confirmation_id)
        if pending is None:
            return False
        pending.resolve(approved)
        return True


class SafetyGate:
    """Point de passage unique avant tout clic potentiellement critique."""

    def __init__(
        self,
        detector: CriticalActionDetector,
        provider: ConfirmationProvider,
        dry_run: bool = False,
    ) -> None:
        self.detector = detector
        self.provider = provider
        self.dry_run = dry_run

    def authorize(self, element: ElementInfo) -> SafetyAssessment:
        """Retourne l'évaluation si le clic est permis, lève sinon.

        - Action non critique : autorisée.
        - Action critique + dry-run : autorisée en simulation uniquement
          (l'appelant ne doit pas cliquer réellement).
        - Action critique : confirmation explicite obligatoire.
        """
        assessment = self.detector.assess(element)
        if not assessment.is_critical:
            return assessment
        log.warning(
            "action critique détectée : %s",
            assessment.describe(),
            extra={"extra_fields": {"selector": element.selector, "url": element.url}},
        )
        if self.dry_run:
            log.info("dry-run : action critique simulée, aucun clic réel")
            return assessment
        if not self.provider.confirm(element, assessment):
            raise CriticalActionDenied(
                f"Action critique refusée/non confirmée : "
                f"{element.text or element.selector} ({assessment.describe()})"
            )
        return assessment
