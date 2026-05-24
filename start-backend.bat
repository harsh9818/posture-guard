@echo off
echo Starting PostureGuard Backend...
cd /d D:\posture-guard\backend
call .venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
pause
