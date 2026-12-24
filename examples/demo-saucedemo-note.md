# Note de démo SauceDemo

- Cible : https://www.saucedemo.com (compte public de démo
  `standard_user` / `secret_sauce`, lu depuis `.env`).
- Dans l'environnement de développement, `curl` obtenait bien
  `HTTP 200` du site, mais Chromium (Playwright) ne pouvait pas établir
  de tunnel HTTPS sortant à travers le proxy de l'environnement :
  `Page.goto: net::ERR_TUNNEL_CONNECTION_FAILED` (constaté aussi sur
  example.com et the-internet.herokuapp.com — blocage réseau du
  navigateur, pas du site ni du code).
- Le parcours complet a donc été prouvé sur le site local inclus
  (`demo_site/`, mêmes sélecteurs, même compte) :
  voir `demo-local.log`, `demo-guide-local.md`, `verification.log`.
- Sur un réseau ouvert, la démo SauceDemo se lance telle quelle :
  `python scripts/demo_saucedemo.py`
  (ou `python -m omnipilot.cli demo` pour confirmer « Finish » au terminal).
