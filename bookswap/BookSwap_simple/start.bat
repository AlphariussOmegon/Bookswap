@echo off
cd /d %~dp0
if not exist .venv\Scripts\python.exe (
    echo Virtual environment .venv not found.
    echo Run: py -m venv .venv
    echo Then: .venv\Scripts\python -m pip install -r requirements.txt
    pause
    exit /b 1
)
.venv\Scripts\python -m uvicorn app.main:app --reload
