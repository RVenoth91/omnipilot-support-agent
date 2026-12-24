@echo off
chcp 65001 >nul
title OmniPilot Support Agent - Venoth RAJASEKARAN
cd /d "%~dp0"

echo ============================================================
echo   OmniPilot Support Agent - par Venoth RAJASEKARAN
echo ============================================================
echo.
echo Premier lancement : l'installation se fait toute seule,
echo cela peut prendre quelques minutes. Ne fermez pas cette fenetre.
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py -3"
) else (
    set "PY=python"
)

%PY% --version >nul 2>nul
if errorlevel 1 goto pas_de_python

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creation de l'environnement Python...
    %PY% -m venv .venv
    if errorlevel 1 goto erreur
)

if not exist ".venv\.omnipilot-installed" (
    echo [2/4] Installation des bibliotheques...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    if errorlevel 1 goto erreur
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto erreur
    echo [3/4] Installation du navigateur Chromium...
    ".venv\Scripts\python.exe" -m playwright install chromium
    if errorlevel 1 goto erreur
    echo installe > ".venv\.omnipilot-installed"
)

if not exist ".env" copy ".env.example" ".env" >nul

echo [4/4] Demarrage de l'interface...
echo.
echo Votre navigateur va s'ouvrir sur http://127.0.0.1:8000
echo Laissez cette fenetre ouverte pendant l'utilisation.
echo Pour arreter OmniPilot : fermez cette fenetre ou Ctrl+C.
echo.

start "" cmd /c "timeout /t 3 >nul && start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m omnipilot.cli serve --port 8000
goto fin

:pas_de_python
echo Python est introuvable sur cet ordinateur.
echo.
echo 1. Allez sur https://www.python.org/downloads/
echo 2. Installez Python 3.12
echo 3. IMPORTANT : cochez la case "Add Python to PATH"
echo 4. Puis double-cliquez a nouveau sur ce fichier.
echo.
pause
exit /b 1

:erreur
echo.
echo Une erreur s'est produite pendant l'installation.
echo Copiez le message affiche ci-dessus et envoyez-le a Sésame,
echo il vous dira exactement quoi corriger.
echo.
pause
exit /b 1

:fin
pause
