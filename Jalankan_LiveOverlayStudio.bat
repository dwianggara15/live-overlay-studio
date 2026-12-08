@echo off
cd /d "%~dp0"
echo Menyalakan LiveStage Studio di http://localhost:3500 ...
start "" http://localhost:3500
".venv\Scripts\python.exe" -m uvicorn app.main:fast_app --host 127.0.0.1 --port 3500 --workers 1
pause
