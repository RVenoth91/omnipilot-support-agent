<p align="center">
  <img src="omnipilot/static/logo-black.svg" alt="Logo de Venoth RAJASEKARAN" width="120">
</p>

# OmniPilot Support Agent

<p align="center">
  <a href="docs/OmniPilot-Guide-Debutant.pdf"><img src="https://img.shields.io/badge/%F0%9F%8C%B1_Guide_d%C3%A9butant_PDF-2EA44F?style=for-the-badge" alt="Guide débutant PDF" /></a>
  <a href="docs/OmniPilot-Mode-d-emploi.pdf"><img src="https://img.shields.io/badge/%F0%9F%93%98_Manuel_complet_PDF-0B2A5B?style=for-the-badge" alt="Manuel complet PDF" /></a>
  <a href="https://github.com/RVenoth91/omnipilot-support-agent/actions/workflows/tests.yml"><img src="https://github.com/RVenoth91/omnipilot-support-agent/actions/workflows/tests.yml/badge.svg" alt="Tests automatiques" /></a>
</p>

**Agent opérateur web autonome pour le support logiciel** — par **Venoth RAJASEKARAN**.

OmniPilot se connecte à une application web, navigue, remplit des formulaires,
clique, extrait de l'information… et surtout : **il n'exécute jamais une action
irréversible sans confirmation explicite**, et **il transforme chaque parcours
réussi en guide GPS étape par étape** pour l'utilisateur final.

## Documentation — choisissez votre niveau

- 🌱 **[Guide débutant (PDF, 12 pages)](docs/OmniPilot-Guide-Debutant.pdf)** — vous ne connaissez rien à l'informatique ? Commencez ici : téléchargement, installation de Python et démarrage en double-clic, pas à pas, sans aucune commande à taper.
- 📘 **[Manuel complet (PDF, 20 pages)](docs/OmniPilot-Mode-d-emploi.pdf)** — vous êtes à l'aise avec un ordinateur ? Configuration détaillée, ligne de commande, sécurité, architecture et création de vos propres parcours.

![Interface web d'OmniPilot Support Agent](examples/interface-omnipilot.png)

## Fonctionnalités

1. **Connexion sécurisée** — identifiants lus depuis `.env` (jamais en dur,
   jamais journalisés, jamais transmis par l'API web), session Playwright
   (cookies + storage) sauvegardée/restaurée dans `data/session_state.json`
   avec permissions `0600`.
2. **Navigation intelligente** — cœur **Playwright** (DOM, formulaires
   complexes, clics, extraction, captures d'écran) + adaptateur
   **browser-use** optionnel (vision + DOM, tâche en langage naturel),
   importé paresseusement : le cœur fonctionne et passe tous les tests
   sans browser-use ni clé LLM.
3. **Sécurité critique** — avant chaque clic, l'élément est inspecté
   (texte, `aria-label`, type, action du formulaire, URL) et confronté à
   des heuristiques explicites FR/EN (envoi, paiement, suppression,
   validation définitive, publication… + mots-clés configurables).
   Action critique = **confirmation obligatoire** : `CONFIRMER` dans le
   terminal en CLI, validation dans l'interface web en mode UI.
   Expiration du délai = refus. Mode **dry-run** disponible.
   Aucun contournement silencieux.
4. **Mode GPS / Guide utilisateur** — chaque parcours est enregistré en
   **SQLite** (parcours, étapes horodatées, URL, sélecteur, capture) et
   génère un guide **Markdown + JSON** du type
   `Connexion > Panier > Checkout > Finish`, consultable en CLI et en UI.
5. **Interface web moderne** — **FastAPI + HTML/Tailwind**, logo de
   l'auteur, lancement de parcours, suivi des étapes en direct (polling),
   validation/refus des actions critiques en attente, consultation des
   guides, API REST validée par Pydantic, endpoint `/api/health`.

## Installation

Prérequis : Python ≥ 3.11.

```bash
cd omnipilot-support-agent
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env               # puis adaptez .env
```

Couche IA optionnelle (browser-use) :

```bash
pip install -r requirements-ai.txt
# puis définissez OPENAI_API_KEY ou ANTHROPIC_API_KEY dans .env
python -m omnipilot.cli ai-status
```

> **Pourquoi browser-use est dans `requirements-ai.txt` ?** Il tire de
> nombreuses dépendances LLM et exige une clé API. Le séparer garantit que
> le cœur — celui qui porte la sécurité critique — s'installe vite, se
> teste hors ligne et ne casse jamais à cause d'une dépendance IA.
> L'adaptateur (`omnipilot/ai_adapter.py`) est réellement câblé : dès que
> le paquet et une clé sont présents, `ai-task` pilote un agent browser-use.

## Configuration (.env)

| Variable | Rôle |
|---|---|
| `OMNIPILOT_TARGET_URL` | Site cible (défaut : `https://www.saucedemo.com`) |
| `OMNIPILOT_USERNAME` / `OMNIPILOT_PASSWORD` | Identifiants de connexion |
| `OMNIPILOT_HEADLESS` | `true` = navigateur sans fenêtre |
| `OMNIPILOT_DRY_RUN` | `true` = clics critiques simulés, jamais exécutés |
| `OMNIPILOT_DATABASE_PATH` | Base SQLite (défaut `data/omnipilot.db`) |
| `OMNIPILOT_SESSION_PATH` | Session/cookies (défaut `data/session_state.json`) |
| `OMNIPILOT_CRITICAL_KEYWORDS` | Mots-clés critiques supplémentaires (virgules) |
| `OMNIPILOT_CONFIRMATION_TIMEOUT_S` | Délai de confirmation web (expiration = refus) |
| `OMNIPILOT_PROXY` | Proxy navigateur (sinon `HTTPS_PROXY` de l'OS) |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | Clé LLM pour browser-use (optionnel) |

Le `.env` réel est dans `.gitignore` : **ne le commitez jamais**.

## Utilisation

### Interface web

```bash
python -m omnipilot.cli serve --port 8000
# puis http://127.0.0.1:8000
```

### Ligne de commande

```bash
python -m omnipilot.cli demo                    # démo SauceDemo, confirmation terminale
python -m omnipilot.cli demo --deny-critical    # non interactif : critique bloqué
python scripts/demo_local.py                    # même parcours sur le site local inclus
python -m omnipilot.cli visit https://example.com
python -m omnipilot.cli guides list
python -m omnipilot.cli guides show 1           # Markdown
python -m omnipilot.cli guides show 1 --json    # JSON structuré
python -m omnipilot.cli ai-status
python -m omnipilot.cli ai-task "ouvre le site et trouve la page des tarifs"
```

### API REST (extraits)

```
GET  /api/health
POST /api/runs                      {"workflow": "saucedemo_demo", "dry_run": false}
GET  /api/runs  ·  GET /api/runs/{id}        (avec les étapes)
GET  /api/confirmations/pending
POST /api/confirmations/{id}        {"approved": true}
GET  /api/guides  ·  GET /api/guides/{id}
```

## Démonstration

Le parcours de démo : connexion (`.env`) → catalogue → ajout au panier →
checkout → formulaire (prénom/nom/code postal) → récapitulatif → bouton
**« Finish »**, qui finalise la commande : **action critique, bloquée sans
confirmation**. Le guide GPS est généré dans tous les cas.

- `scripts/demo_saucedemo.py` — sur https://www.saucedemo.com
  (compte public de démo `standard_user` / `secret_sauce`).
- `scripts/demo_local.py` — même parcours, mêmes sélecteurs, sur le site
  local inclus dans `demo_site/` (utile derrière un proxy filtrant).

**Résultat obtenu lors du développement** (environnement de test : le
navigateur Chromium ne pouvait pas établir de tunnel HTTPS sortant —
`ERR_TUNNEL_CONNECTION_FAILED` — alors que le site répondait en `curl` ;
la démo a donc été prouvée sur le site local, et le script SauceDemo est
prêt à lancer sur un réseau ouvert) :

```
Parcours #1 : blocked
Parcours réussi jusqu'au récapitulatif ; le clic critique « Finish »
a été bloqué sans confirmation (sécurité prouvée).
  1. [goto]    la page de connexion
  2. [fill]    le champ « Username »
  3. [fill]    le champ « Password » (valeur masquée)
  4. [click]   le bouton « Login »
  5. [extract] le premier produit : « Sauce Labs Backpack »
  6. [click]   « Add to cart »
  7. [click]   l'icône panier
  8. [click]   le bouton « Checkout »
  9-11. [fill] First Name / Last Name / Zip Code
 12. [click]   le bouton « Continue »
 13. [extract] le total : « Total: 32,39 € »
 14. [blocked] le bouton « Finish » (finalisation de commande)
Guide GPS #1 enregistré en base et exporté dans examples/
```

Preuves incluses dans `examples/` : guide généré, log de démo, capture
avant le clic critique, vérifications CLI/SQLite.

## Tests

```bash
python -m pytest -q
```

24 tests : détection critique FR/EN, blocage sans confirmation,
autorisation avec confirmation, dry-run, confirmation terminale et web
(timeout = refus), base SQLite, génération de guide, API (santé, guides,
validation 422, confirmations), configuration `.env`, couche IA absente.

## Architecture

```
omnipilot/
  config.py          Configuration .env centralisée, secrets masqués
  safety.py          Détecteur critique + SafetyGate + confirmations
                     (terminal / deny-all / callback / file web)
  browser_engine.py  Playwright : session persistante, clics gardés, captures
  agent.py           Parcours métier, enregistrement des étapes, guides
  database.py        SQLite : runs / steps / guides (schéma idempotent)
  guide.py           Génération du guide GPS Markdown + JSON
  ai_adapter.py      browser-use optionnel (import paresseux)
  api.py             FastAPI : UI + API REST + confirmations web
  cli.py             Interface en ligne de commande
  static/            Interface web + logos de Venoth RAJASEKARAN
demo_site/           Site de démonstration local (mêmes sélecteurs que SauceDemo)
scripts/             Démos SauceDemo et locale
tests/               Suite pytest
examples/            Preuves de démo (guide, logs, capture)
data/                Base SQLite, session, captures (générés, non versionnés)
```

## Sécurité — principes

- Aucun secret dans le code, les logs, l'API ou les guides.
- Toute action critique exige une confirmation explicite et traçable ;
  le refus et l'expiration bloquent l'action.
- Le mode dry-run permet d'auditer un parcours sans aucun effet réel.
- Session/cookies en fichier `0600`, exclus de Git et des archives.

## Limites honnêtes

- La détection critique repose sur des heuristiques explicites (texte,
  type, URL) : très lisibles et testées, mais un bouton au libellé
  trompeur peut échapper — ajoutez vos mots-clés métier via
  `OMNIPILOT_CRITICAL_KEYWORDS`.
- browser-use pilote son propre navigateur : la SafetyGate ne peut pas
  intercepter chacun de ses clics internes. L'adaptateur impose donc la
  règle de sécurité dans le prompt et réserve la couche IA à la
  lecture/navigation ; les actions engageantes passent par les parcours
  Playwright gardés.
- Les parcours fournis ciblent SauceDemo / le site local ; pour un autre
  logiciel, écrivez un parcours dans `agent.py` en réutilisant
  `BrowserEngine` (chaque clic reste gardé automatiquement).
- L'UI suit les étapes par polling (2 s) : simple et robuste, pas de
  WebSocket à maintenir.

## Auteur

<p>
  <img src="omnipilot/static/logo-white.svg" alt="" width="48" style="background:#111;border-radius:8px;padding:4px">
  <strong>Venoth RAJASEKARAN</strong> — OmniPilot Support Agent © 2026. Tous droits réservés (voir LICENSE).
</p>
