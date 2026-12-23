@echo off
REM Start the API locally on http://127.0.0.1:8000 (docs at /docs).
REM "run_dev.bat lan" listens on every network interface instead, so a phone on the same Wi-Fi can
REM reach it (needed for the Android app in Expo Go). Use it only on a network you trust.
cd /d "%~dp0"
set AC_HOST=127.0.0.1
if /i "%~1"=="lan" set AC_HOST=0.0.0.0
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements-dev.txt
)
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m app.seed
.venv\Scripts\uvicorn app.main:app --reload --host %AC_HOST% --port 8000
