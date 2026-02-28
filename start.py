#!/usr/bin/env python3
"""
start.py — Safe launcher for the ReAct Agent chat app
======================================================
Checks for common problems before starting the server:
  1. .env file / MODEL_API_KEY present
  2. All packages installed
  3. Port 8000 not already in use

Usage:
  python start.py
"""

import sys
import os
import socket
import subprocess

# ── 1. Check .env / API key ───────────────────────────────────────────────────
print("🔍 Checking environment...")

env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    from dotenv import load_dotenv
    load_dotenv(env_path)
    print("  ✅ .env file found and loaded")
else:
    print("  ⚠️  No .env file found — creating a template...")
    with open(env_path, "w") as f:
        f.write("MODEL_API_KEY=your-github-or-openai-api-key-here\n")
    print("  📝 Created .env — please edit it and add your MODEL_API_KEY, then re-run.")
    sys.exit(1)

api_key = os.getenv("MODEL_API_KEY", "")
if not api_key or api_key == "your-github-or-openai-api-key-here":
    print("  ❌ MODEL_API_KEY is not set in .env")
    print("     Edit .env and add:  MODEL_API_KEY=sk-...")
    sys.exit(1)
else:
    print(f"  ✅ MODEL_API_KEY found ({api_key[:8]}...)")

# ── 2. Check required packages ────────────────────────────────────────────────
print("\n🔍 Checking packages...")
required = ["fastapi", "uvicorn", "langgraph", "langchain", "langchain_openai", "wikipedia", "dotenv"]
missing = []
for pkg in required:
    try:
        __import__(pkg)
        print(f"  ✅ {pkg}")
    except ImportError:
        print(f"  ❌ {pkg} — NOT installed")
        missing.append(pkg)

if missing:
    print(f"\n  Run:  pip install -r requirements.txt")
    sys.exit(1)

# ── 3. Check port availability ────────────────────────────────────────────────
print("\n🔍 Checking port 8000...")
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    in_use = s.connect_ex(("127.0.0.1", 8000)) == 0

if in_use:
    print("  ⚠️  Port 8000 is already in use!")
    print("     Kill the existing process:")
    print("       macOS/Linux:  lsof -ti:8000 | xargs kill -9")
    print("       Windows:      netstat -ano | findstr :8000  then  taskkill /PID <pid> /F")
    print("\n     Or change the port:")
    print("       uvicorn main:app --port 8001")
    print("     And update API_BASE in index.html to http://localhost:8001")
    sys.exit(1)
else:
    print("  ✅ Port 8000 is free")

# ── 4. Launch ─────────────────────────────────────────────────────────────────
print("\n🚀 Starting FastAPI server on http://localhost:8000")
print("   Open index.html in your browser to use the chat UI")
print("   Press Ctrl+C to stop\n")

try:
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
except KeyboardInterrupt:
    print("\n👋 Server stopped.")