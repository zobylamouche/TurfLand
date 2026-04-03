@echo off
echo === Turfland Frontend ===
cd /d "%~dp0frontend"

where npm >nul 2>nul
if errorlevel 1 (
    echo Node.js n'est pas installe. Telecharge-le sur https://nodejs.org
    pause
    exit /b 1
)

if not exist "node_modules" (
    echo Installation des dependances npm...
    npm install
)

echo.
echo Frontend disponible sur http://localhost:3000
echo Accessible depuis ton telephone sur le meme reseau WiFi
echo.
npm run dev
pause
