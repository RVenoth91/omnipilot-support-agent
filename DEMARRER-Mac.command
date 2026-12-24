#!/bin/bash
# OmniPilot Support Agent — par Venoth RAJASEKARAN
# Double-cliquez ce fichier pour tout installer (1re fois) puis lancer l'interface.
cd "$(dirname "$0")" || exit 1

echo "============================================================"
echo "  OmniPilot Support Agent - par Venoth RAJASEKARAN"
echo "============================================================"
echo
echo "Premier lancement : l'installation se fait toute seule,"
echo "cela peut prendre quelques minutes. Ne fermez pas cette fenêtre."
echo

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 est introuvable sur cet ordinateur."
  echo "Installez Python 3.12 depuis https://www.python.org/downloads/"
  echo "puis double-cliquez à nouveau sur ce fichier."
  read -r -p "Appuyez sur Entrée pour fermer..."
  exit 1
fi

set -e

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] Création de l'environnement Python..."
  python3 -m venv .venv
fi

if [ ! -f ".venv/.omnipilot-installed" ]; then
  echo "[2/4] Installation des bibliothèques..."
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
  echo "[3/4] Installation du navigateur Chromium..."
  .venv/bin/python -m playwright install chromium
  touch .venv/.omnipilot-installed
fi

[ -f ".env" ] || cp .env.example .env

echo "[4/4] Démarrage de l'interface..."
echo
echo "Votre navigateur va s'ouvrir sur http://127.0.0.1:8000"
echo "Laissez cette fenêtre ouverte pendant l'utilisation."
echo "Pour arrêter OmniPilot : fermez cette fenêtre ou Ctrl+C."
echo

(sleep 3 && open "http://127.0.0.1:8000") &
exec .venv/bin/python -m omnipilot.cli serve --port 8000
