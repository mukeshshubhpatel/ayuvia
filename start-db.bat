@echo off
REM Starts the local PostgreSQL 17 server (user install, no admin needed) on localhost:5432.
set "PGBIN=%LOCALAPPDATA%\Programs\PostgreSQL17\bin"
set "PGDATA=%LOCALAPPDATA%\PostgreSQL17\data"
if not exist "%PGBIN%\pg_ctl.exe" (
  echo PostgreSQL is not installed at %PGBIN%. The API will need AC_DATABASE_URL pointed elsewhere.
  exit /b 1
)
"%PGBIN%\pg_ctl.exe" -D "%PGDATA%" status >nul 2>&1 && (echo PostgreSQL is already running.& exit /b 0)
"%PGBIN%\pg_ctl.exe" -D "%PGDATA%" -l "%LOCALAPPDATA%\PostgreSQL17\server.log" -w start
