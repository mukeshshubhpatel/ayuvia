@echo off
REM Stops the local PostgreSQL 17 server.
"%LOCALAPPDATA%\Programs\PostgreSQL17\bin\pg_ctl.exe" -D "%LOCALAPPDATA%\PostgreSQL17\data" -m fast stop
