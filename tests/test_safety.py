"""Preuves de sécurité : détection critique, blocage sans confirmation,
autorisation avec confirmation, dry-run, confirmation web."""
import pytest

from omnipilot.safety import (
    CallbackConfirmation,
    CriticalActionDenied,
    CriticalActionDetector,
    DenyAllConfirmation,
    ElementInfo,
    SafetyGate,
    TerminalConfirmation,
    WebConfirmationManager,
)

FINISH = ElementInfo(text="Finish", element_type="submit",
                     url="https://www.saucedemo.com/checkout-step-two.html",
                     selector="#finish")
LOGIN = ElementInfo(text="Login", element_type="submit",
                    url="https://www.saucedemo.com/", selector="#login-button")


def test_finish_is_critical():
    assessment = CriticalActionDetector().assess(FINISH)
    assert assessment.is_critical
    assert assessment.risk_level == "high"
    assert assessment.reasons


@pytest.mark.parametrize("text", [
    "Envoyer l'e-mail", "Payer maintenant", "Supprimer le compte",
    "Valider définitivement", "Place order", "Delete", "Publier",
])
def test_critical_keywords_fr_en(text):
    el = ElementInfo(text=text, element_type="button", selector="#x")
    assert CriticalActionDetector().assess(el).is_critical


def test_login_is_not_critical():
    assert not CriticalActionDetector().assess(LOGIN).is_critical


def test_extra_keywords_configurable():
    detector = CriticalActionDetector(extra_keywords=("archiver",))
    el = ElementInfo(text="Archiver le dossier", selector="#a")
    assert detector.assess(el).is_critical


def test_critical_blocked_without_confirmation():
    gate = SafetyGate(CriticalActionDetector(), DenyAllConfirmation())
    with pytest.raises(CriticalActionDenied):
        gate.authorize(FINISH)


def test_critical_allowed_with_explicit_confirmation():
    gate = SafetyGate(
        CriticalActionDetector(),
        CallbackConfirmation(lambda el, a: True),
    )
    assert gate.authorize(FINISH).is_critical  # autorisé, mais reconnu critique


def test_non_critical_never_asks_confirmation():
    def explode(el, a):  # ne doit jamais être appelé
        raise AssertionError("confirmation demandée pour une action anodine")

    gate = SafetyGate(CriticalActionDetector(), CallbackConfirmation(explode))
    assert not gate.authorize(LOGIN).is_critical


def test_dry_run_simulates_without_asking():
    gate = SafetyGate(CriticalActionDetector(), DenyAllConfirmation(), dry_run=True)
    assert gate.authorize(FINISH).is_critical  # simulé, pas d'exception


def test_terminal_confirmation_requires_exact_word():
    detector = CriticalActionDetector()
    assessment = detector.assess(FINISH)
    assert TerminalConfirmation(lambda prompt: "CONFIRMER").confirm(FINISH, assessment)
    assert not TerminalConfirmation(lambda prompt: "oui").confirm(FINISH, assessment)
    assert not TerminalConfirmation(lambda prompt: "").confirm(FINISH, assessment)


def test_web_confirmation_resolve_and_timeout():
    manager = WebConfirmationManager(timeout_s=0.2)
    # Timeout = refus (aucun accord tacite)
    assert manager.confirm(FINISH, CriticalActionDetector().assess(FINISH)) is False
    assert manager.list_pending() == []

    import threading

    manager2 = WebConfirmationManager(timeout_s=5)
    result = {}

    def run():
        result["approved"] = manager2.confirm(
            FINISH, CriticalActionDetector().assess(FINISH)
        )

    thread = threading.Thread(target=run)
    thread.start()
    for _ in range(100):
        pending = manager2.list_pending()
        if pending:
            break
        thread.join(timeout=0.05)
    assert pending and pending[0]["text"] == "Finish"
    assert manager2.resolve(pending[0]["id"], True)
    thread.join(timeout=5)
    assert result["approved"] is True
    assert manager2.resolve("inexistant", True) is False
