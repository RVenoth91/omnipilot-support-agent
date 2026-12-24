@echo off
chcp 65001 >nul
title Tests OmniPilot - Venoth RAJASEKARAN
cd /d "%~dp0"
color 0F

echo ============================================================
echo   TESTS OMNIPILOT - par Venoth RAJASEKARAN
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" goto pas_installe
if not exist "tests" goto mauvais_dossier

echo Je lance les 24 tests, cela prend quelques secondes...
echo Ne fermez pas cette fenetre.
echo.
".venv\Scripts\python.exe" -m pytest -q
set RESULTAT=%errorlevel%
echo.

if %RESULTAT%==0 goto reussi

color 0C
echo ============================================================
echo   UN TEST A ECHOUE
echo ============================================================
echo Copiez tout le texte affiche au-dessus et envoyez-le a Sesame.
echo Il vous dira exactement quoi corriger.
echo.
pause
exit /b %RESULTAT%

:reussi
color 0A
echo ============================================================
echo   BRAVO : TOUS LES TESTS SONT REUSSIS !
echo ============================================================
echo OmniPilot fonctionne correctement sur votre ordinateur.
echo Vous pouvez fermer cette fenetre.
echo.
pause
exit /b 0

:pas_installe
color 0E
echo OmniPilot n'est pas encore installe dans ce dossier.
echo.
echo 1. Double-cliquez d'abord DEMARRER-Windows.bat
echo 2. Laissez l'installation se terminer
echo 3. Puis double-cliquez a nouveau TESTER-Windows.bat
echo.
pause
exit /b 1

:mauvais_dossier
color 0E
echo Ce fichier n'est pas dans le bon dossier.
echo.
echo Deplacez TESTER-Windows.bat dans le dossier
echo "omnipilot-support-agent", a cote de DEMARRER-Windows.bat,
echo puis double-cliquez-le.
echo.
pause
exit /b 1
