@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installing/checking dependencies...
python -m pip install -q -r requirements.txt

echo Starting Dental Production Tracker...
start "" http://127.0.0.1:5151/
python app.py

pause
