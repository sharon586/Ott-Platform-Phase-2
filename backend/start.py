#!/usr/bin/env python3
"""
ArcticStream OTT Platform — Backend Startup Script
Run this to set up and start the FastAPI backend.
"""
import subprocess
import sys
import os
import shutil


def run(cmd, **kwargs):
    print(f"  → {cmd}")
    result = subprocess.run(cmd, shell=True, **kwargs)
    if result.returncode != 0:
        print(f"  ✗ Command failed: {cmd}")
        sys.exit(1)
    return result


def main():
    print("\n╔══════════════════════════════════════════╗")
    print("║   ArcticStream — Backend Setup           ║")
    print("╚══════════════════════════════════════════╝\n")

    # 1. Check Python
    print("① Checking Python version…")
    if sys.version_info < (3, 10):
        print("  ✗ Python 3.10+ required")
        sys.exit(1)
    print(f"  ✓ Python {sys.version.split()[0]}")

    # 2. Change to backend dir
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(backend_dir)
    print(f"  ✓ Working directory: {backend_dir}")

    # 3. Create .env if not present
    print("\n② Setting up environment…")
    if not os.path.exists(".env"):
        shutil.copy(".env.example", ".env")
        print("  ✓ Created .env from .env.example")
        print("  ⚠  Edit .env and set your DATABASE_URL before continuing!")
        print("     Example: DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/ott_platform")
        input("\n  Press Enter when .env is configured…\n")
    else:
        print("  ✓ .env already exists")

    # 4. Install dependencies
    print("\n③ Installing Python dependencies…")
    run(f"{sys.executable} -m pip install -r requirements.txt -q")
    print("  ✓ Dependencies installed")

    # 5. Create media dirs
    print("\n④ Creating media directories…")
    for d in ["media/videos", "media/music", "media/thumbnails"]:
        os.makedirs(d, exist_ok=True)
    print("  ✓ media/videos, media/music, media/thumbnails created")

    # 6. Start server
    print("\n⑤ Starting FastAPI server…")
    print("  ✓ API docs will be available at: http://localhost:8000/api/docs")
    print("  ✓ Default admin: admin@ottplatform.com / Admin@123")
    print("\n  Press Ctrl+C to stop the server\n")
    print("─" * 50)

    os.execvp(sys.executable, [
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload",
        "--reload-dir", ".",
    ])


if __name__ == "__main__":
    main()
