@echo off
echo === Turfland Backend ===
cd /d "%~dp0backend"

if not exist ".venv" (
    echo Creation de l'environnement virtuel...
    python -m venv .venv
)

call .venv\Scripts\activate

echo Installation des dependances...
pip install -r requirements.txt -q

echo.
echo Backend disponible sur http://localhost:8080
echo API docs : http://localhost:8080/docs
echo.
python main.py
pause
