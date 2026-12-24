"""Moteur navigateur Playwright : navigation, formulaires, clics gardés.

Chaque clic passe par la SafetyGate : l'élément est inspecté (texte,
aria-label, type, action du formulaire, URL) AVANT le clic, et toute
action critique exige une confirmation explicite.
La session (cookies + storage) est sauvegardée/restaurée via storage_state,
avec permissions de fichier restreintes (0600) quand l'OS le permet.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path
from types import TracebackType

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

from .config import Settings
from .logging_config import get_logger
from .safety import CriticalActionDenied, ElementInfo, SafetyGate

log = get_logger("omnipilot.browser")

_INSPECT_JS = """
(el) => ({
  text: (el.innerText || el.value || '').trim().slice(0, 200),
  ariaLabel: el.getAttribute('aria-label') || '',
  type: el.getAttribute('type') || el.tagName.toLowerCase(),
  formAction: el.form ? (el.form.getAttribute('action') || '') : '',
})
"""


class BrowserEngine:
    def __init__(self, settings: Settings, gate: SafetyGate) -> None:
        self.settings = settings
        self.gate = gate
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self.page: Page | None = None

    # -- cycle de vie ------------------------------------------------------
    def __enter__(self) -> "BrowserEngine":
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def _proxy_config(self) -> dict | None:
        """Proxy explicite pour Chromium (les variables d'env ne suffisent pas)."""
        raw = self.settings.proxy_url.strip()
        if not raw:
            return None
        from urllib.parse import unquote, urlparse

        parsed = urlparse(raw if "://" in raw else f"http://{raw}")
        if not parsed.hostname:
            return None
        server = f"{parsed.scheme}://{parsed.hostname}"
        if parsed.port:
            server += f":{parsed.port}"
        config: dict = {"server": server, "bypass": "localhost,127.0.0.1"}
        if parsed.username:
            config["username"] = unquote(parsed.username)
        if parsed.password:
            config["password"] = unquote(parsed.password)
        return config  # jamais journalisé : peut contenir des identifiants

    def start(self) -> Page:
        self._playwright = sync_playwright().start()
        launch_kwargs: dict = {"headless": self.settings.headless}
        proxy = self._proxy_config()
        if proxy:
            launch_kwargs["proxy"] = proxy
            log.info("proxy navigateur configuré (valeur masquée)")
        self._browser = self._playwright.chromium.launch(**launch_kwargs)
        context_kwargs: dict = {"viewport": {"width": 1280, "height": 800}}
        if self.settings.session_path.exists():
            context_kwargs["storage_state"] = str(self.settings.session_path)
            log.info("session restaurée depuis %s", self.settings.session_path)
        self._context = self._browser.new_context(**context_kwargs)
        self.page = self._context.new_page()
        return self.page

    def save_session(self) -> None:
        if self._context is None:
            return
        self.settings.session_path.parent.mkdir(parents=True, exist_ok=True)
        self._context.storage_state(path=str(self.settings.session_path))
        try:
            os.chmod(self.settings.session_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass  # système de fichiers sans permissions POSIX
        log.info("session sauvegardée (cookies + storage)")

    def close(self) -> None:
        try:
            self.save_session()
        finally:
            if self._context:
                self._context.close()
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
            self.page = None

    # -- actions -------------------------------------------------------------
    @property
    def _page(self) -> Page:
        if self.page is None:
            raise RuntimeError("Navigateur non démarré : utilisez start() ou with.")
        return self.page

    @property
    def current_url(self) -> str:
        return self._page.url

    def goto(self, url: str) -> str:
        self._page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        log.info("navigation vers %s", url)
        return self._page.url

    def title(self) -> str:
        return self._page.title()

    def text_content(self, selector: str, timeout_ms: int = 10_000) -> str:
        locator = self._page.locator(selector).first
        locator.wait_for(state="visible", timeout=timeout_ms)
        return (locator.inner_text() or "").strip()

    def fill(self, selector: str, value: str, *, secret: bool = False) -> None:
        """Remplit un champ. La valeur n'est jamais journalisée si secret=True."""
        locator = self._page.locator(selector).first
        locator.wait_for(state="visible", timeout=15_000)
        locator.fill(value)
        log.info(
            "champ rempli : %s%s", selector, " (valeur masquée)" if secret else ""
        )

    def inspect(self, selector: str) -> ElementInfo:
        locator = self._page.locator(selector).first
        locator.wait_for(state="visible", timeout=15_000)
        info = locator.evaluate(_INSPECT_JS)
        return ElementInfo(
            text=info.get("text", ""),
            aria_label=info.get("ariaLabel", ""),
            element_type=info.get("type", ""),
            form_action=info.get("formAction", ""),
            url=self._page.url,
            selector=selector,
        )

    def click(self, selector: str) -> ElementInfo:
        """Clique après passage par la SafetyGate.

        Lève CriticalActionDenied si l'action est critique et non confirmée.
        En dry-run, une action critique est simulée (aucun clic réel).
        """
        element = self.inspect(selector)
        assessment = self.gate.authorize(element)  # peut lever CriticalActionDenied
        if assessment.is_critical and self.gate.dry_run:
            log.info("dry-run : clic critique simulé sur %s", selector)
            return element
        self._page.locator(selector).first.click(timeout=15_000)
        self._page.wait_for_load_state("domcontentloaded", timeout=30_000)
        log.info("clic effectué : %s (%s)", selector, element.text[:60])
        return element

    def screenshot(self, name: str) -> str:
        self.settings.screenshot_dir.mkdir(parents=True, exist_ok=True)
        path: Path = self.settings.screenshot_dir / name
        self._page.screenshot(path=str(path))
        return str(path)


__all__ = ["BrowserEngine", "CriticalActionDenied"]
