"""Parcours (workflows) de l'agent : chaque action est enregistrée en base,
puis transformée en guide GPS. Les clics critiques passent par la SafetyGate.
"""
from __future__ import annotations

from dataclasses import dataclass

from .browser_engine import BrowserEngine
from .config import Settings
from .database import Repository
from .guide import build_guide
from .logging_config import get_logger
from .models import Step
from .safety import (
    ConfirmationProvider,
    CriticalActionDenied,
    CriticalActionDetector,
    SafetyGate,
)

log = get_logger("omnipilot.agent")


@dataclass
class RunResult:
    run_id: int
    status: str               # success | blocked | failed
    summary: str
    guide_id: int | None
    steps: list[Step]


class Agent:
    def __init__(
        self,
        settings: Settings,
        repository: Repository,
        confirmation: ConfirmationProvider,
    ) -> None:
        self.settings = settings
        self.repo = repository
        self.gate = SafetyGate(
            detector=CriticalActionDetector(settings.extra_critical_keywords),
            provider=confirmation,
            dry_run=settings.dry_run,
        )

    # -- utilitaire d'enregistrement ---------------------------------------
    def _record(self, run_id: int, steps: list[Step], step: Step) -> Step:
        saved = self.repo.add_step(run_id, step)
        steps.append(saved)
        log.info(
            "étape %s : %s",
            step.action,
            step.label,
            extra={"extra_fields": {"run_id": run_id, "url": step.url}},
        )
        return saved

    def _finalize(
        self,
        run_id: int,
        title: str,
        target_url: str,
        steps: list[Step],
        status: str,
        summary: str,
    ) -> RunResult:
        guide_id: int | None = None
        if steps:
            markdown, payload = build_guide(title, target_url, steps)
            guide_id = self.repo.save_guide(run_id, title, markdown, payload)
        self.repo.finish_run(run_id, status, summary)
        log.info(
            "parcours terminé : %s (%s)",
            status,
            summary,
            extra={"extra_fields": {"run_id": run_id, "guide_id": guide_id}},
        )
        return RunResult(run_id, status, summary, guide_id, steps)

    # -- parcours démo SauceDemo ---------------------------------------------
    def run_saucedemo_demo(self, demo_label: str = "SauceDemo") -> RunResult:
        """Login (.env) → panier → formulaire checkout → clic critique gardé.

        Le bouton « Finish » finalise la commande : c'est une action critique.
        Sans confirmation explicite, il est bloqué — c'est la preuve de sécurité.
        """
        s = self.settings
        base = s.target_url
        workflow = "saucedemo_demo" if demo_label == "SauceDemo" else "local_demo"
        run_id = self.repo.create_run(workflow, base)
        steps: list[Step] = []
        if not s.has_credentials:
            summary = (
                "Identifiants absents : définissez OMNIPILOT_USERNAME et "
                "OMNIPILOT_PASSWORD dans .env (voir .env.example)."
            )
            return self._finalize(run_id, f"Démo {demo_label}", base, steps, "failed", summary)

        try:
            with BrowserEngine(s, self.gate) as engine:
                engine.goto(base)
                self._record(run_id, steps, Step(
                    action="goto", label=f"la page de connexion ({base})",
                    breadcrumb="Connexion", url=engine.current_url,
                    detail=f"Titre de la page : {engine.title()}",
                ))

                engine.fill("#user-name", s.username)
                self._record(run_id, steps, Step(
                    action="fill", label="le champ « Username » avec votre identifiant",
                    breadcrumb="Connexion > Username", url=engine.current_url,
                    selector="#user-name",
                ))
                engine.fill("#password", s.password, secret=True)
                self._record(run_id, steps, Step(
                    action="fill", label="le champ « Password » (valeur masquée)",
                    breadcrumb="Connexion > Password", url=engine.current_url,
                    selector="#password", detail="Mot de passe lu depuis .env, jamais journalisé.",
                ))
                engine.click("#login-button")
                self._record(run_id, steps, Step(
                    action="click", label="le bouton « Login »",
                    breadcrumb="Connexion > Login", url=engine.current_url,
                    selector="#login-button",
                    detail="Session (cookies) sauvegardée pour les prochains parcours.",
                ))

                product = engine.text_content(".inventory_item_name")
                self._record(run_id, steps, Step(
                    action="extract", label=f"le premier produit du catalogue : « {product} »",
                    breadcrumb="Catalogue > Produits", url=engine.current_url,
                    selector=".inventory_item_name",
                ))
                engine.click("#add-to-cart-sauce-labs-backpack")
                self._record(run_id, steps, Step(
                    action="click", label="« Add to cart » sous le Sauce Labs Backpack",
                    breadcrumb="Catalogue > Add to cart", url=engine.current_url,
                    selector="#add-to-cart-sauce-labs-backpack",
                ))
                engine.click(".shopping_cart_link")
                self._record(run_id, steps, Step(
                    action="click", label="l'icône panier en haut à droite",
                    breadcrumb="Panier", url=engine.current_url,
                    selector=".shopping_cart_link",
                ))
                engine.click("#checkout")
                self._record(run_id, steps, Step(
                    action="click", label="le bouton « Checkout »",
                    breadcrumb="Panier > Checkout", url=engine.current_url,
                    selector="#checkout",
                ))

                for selector, value, label in (
                    ("#first-name", "Venoth", "le champ « First Name »"),
                    ("#last-name", "RAJASEKARAN", "le champ « Last Name »"),
                    ("#postal-code", "75001", "le champ « Zip/Postal Code »"),
                ):
                    engine.fill(selector, value)
                    self._record(run_id, steps, Step(
                        action="fill", label=f"{label} : {value}",
                        breadcrumb=f"Checkout > {label.split('« ')[-1].rstrip(' »')}",
                        url=engine.current_url, selector=selector,
                    ))
                engine.click("#continue")
                self._record(run_id, steps, Step(
                    action="click", label="le bouton « Continue »",
                    breadcrumb="Checkout > Continue", url=engine.current_url,
                    selector="#continue",
                ))

                total = engine.text_content(".summary_total_label")
                self._record(run_id, steps, Step(
                    action="extract", label=f"le total affiché : « {total} »",
                    breadcrumb="Checkout > Récapitulatif", url=engine.current_url,
                    selector=".summary_total_label",
                ))

                shot = engine.screenshot(f"run-{run_id}-avant-finish.png")
                # --- Action critique : finaliser la commande -------------------
                try:
                    engine.click("#finish")
                except CriticalActionDenied as denied:
                    self._record(run_id, steps, Step(
                        action="blocked",
                        label="le bouton « Finish » (finalisation de commande)",
                        breadcrumb="Checkout > Finish", url=engine.current_url,
                        selector="#finish", screenshot=shot,
                        detail=(
                            "Action critique détectée et bloquée faute de "
                            f"confirmation explicite. {denied}"
                        ),
                    ))
                    return self._finalize(
                        run_id, f"{demo_label} : connexion, panier et checkout (commande non finalisée)",
                        base, steps, "blocked",
                        "Parcours réussi jusqu'au récapitulatif ; le clic critique "
                        "« Finish » a été bloqué sans confirmation (sécurité prouvée).",
                    )
                self._record(run_id, steps, Step(
                    action="click", label="le bouton « Finish » (confirmé explicitement)",
                    breadcrumb="Checkout > Finish", url=engine.current_url,
                    selector="#finish", screenshot=shot,
                    detail="Action critique exécutée après confirmation explicite.",
                ))
                confirmation = engine.text_content(".complete-header")
                self._record(run_id, steps, Step(
                    action="extract", label=f"le message de confirmation : « {confirmation} »",
                    breadcrumb="Checkout > Confirmation", url=engine.current_url,
                    selector=".complete-header",
                ))
                return self._finalize(
                    run_id, f"{demo_label} : commande complète", base, steps, "success",
                    "Commande finalisée après confirmation explicite de l'action critique.",
                )
        except Exception as exc:  # échec propre, guide partiel conservé
            log.exception("parcours en échec")
            return self._finalize(
                run_id, f"{demo_label} (parcours interrompu)", base, steps, "failed",
                f"Échec : {type(exc).__name__} : {exc}",
            )

    # -- parcours générique : visite + extraction -----------------------------
    def run_visit(self, url: str) -> RunResult:
        run_id = self.repo.create_run("visit", url)
        steps: list[Step] = []
        try:
            with BrowserEngine(self.settings, self.gate) as engine:
                engine.goto(url)
                title = engine.title()
                self._record(run_id, steps, Step(
                    action="goto", label=f"la page {url}",
                    breadcrumb="Visite", url=engine.current_url,
                    detail=f"Titre : {title}",
                ))
                body = engine.text_content("body")[:500]
                self._record(run_id, steps, Step(
                    action="extract", label="le contenu principal de la page",
                    breadcrumb="Visite > Contenu", url=engine.current_url,
                    selector="body", detail=body.replace("\n", " ")[:300] + "…",
                ))
                return self._finalize(
                    run_id, f"Visite de {url}", url, steps, "success",
                    f"Page visitée : « {title} ».",
                )
        except Exception as exc:
            log.exception("visite en échec")
            return self._finalize(
                run_id, f"Visite de {url} (échec)", url, steps, "failed",
                f"Échec : {type(exc).__name__} : {exc}",
            )
