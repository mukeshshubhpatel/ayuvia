@echo off
REM Starts the API (port 8000) and the website (port 3000) in two windows.
cd /d "%~dp0"
call start-db.bat
start "Aarogya API" cmd /k "cd backend && run_dev.bat"
if not exist apps\web\node_modules (
  pushd apps\web && call npm install && popd
)
start "Aarogya Web" cmd /k "cd apps\web && npm run dev"
echo API:     http://127.0.0.1:8000/docs
echo Website: http://localhost:3000
