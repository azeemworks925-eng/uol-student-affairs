@echo off
rem Start UOL Student Affairs locally: double-click this file.
rem Uses the projects own Python in .venv, so no activation is needed.
rem Close this window (or press Ctrl+C) to stop the server.
cd /d "%~dp0"
title UOL Student Affairs - local server

if not exist ".venv\Scripts\python.exe" (
  echo The virtual environment .venv was not found in %CD%.
  echo Create it once with:  python -m venv .venv
  echo then install with:     .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)

echo Applying any new database changes...
".venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 (
  echo.
  echo Could not reach the database. Check that MySQL is running ^(services: MySQL80^).
  pause
  exit /b 1
)

echo Opening http://127.0.0.1:8000/ in your browser in a few seconds...
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:8000/"

".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
