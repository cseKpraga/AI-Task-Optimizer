#!/usr/bin/env pwsh
# Windows PowerShell helper to init DB and run backend
cd backend
python scripts\init_db.py
uvicorn app:app --reload --host 127.0.0.1 --port 8000
