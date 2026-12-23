@echo off
REM Starts the API where a phone can reach it (port 8000 on your network) and the Android app's
REM dev server. Open Expo Go on the phone (same Wi-Fi) and scan the QR code that appears.
REM Close any API window that is already running first: it only listens on this computer.
cd /d "%~dp0"
call start-db.bat
start "AYUVIA API (network)" cmd /k "cd backend && run_dev.bat lan"
if not exist apps\mobile\node_modules (
  pushd apps\mobile && call npm install && popd
)
start "AYUVIA App" cmd /k "cd apps\mobile && npx expo start"
echo API:  http://%COMPUTERNAME%:8000/docs (also on this computer's Wi-Fi address)
echo App:  scan the QR code in the "AYUVIA App" window with Expo Go
