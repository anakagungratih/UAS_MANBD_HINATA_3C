@echo off
cd /d "%~dp0api"
if exist .venv\Scripts\python.exe goto pasang
py -3 -m venv .venv || python -m venv .venv
:pasang
.venv\Scripts\python -m pip install -q -r requirements.txt
if errorlevel 1 goto selesai
.venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload --reload-dir app
:selesai
pause
