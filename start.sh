#!/bin/bash
# ArcticStream — Launch both backend and frontend

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   ArcticStream — Full Stack Launch       ║"
echo "╚══════════════════════════════════════════╝"
echo ""

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Backend ────────────────────────────────────────────────────────────────
echo "① Starting Backend (FastAPI on :8000)…"
cd "$ROOT_DIR/backend"

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "  ✓ Created .env — edit DATABASE_URL before proceeding"
  echo "  Opening .env for editing (save and close to continue)…"
  ${EDITOR:-nano} .env
fi

pip install -r requirements.txt -q
echo "  ✓ Dependencies installed"

python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "  ✓ Backend PID: $BACKEND_PID"

# ── Frontend ───────────────────────────────────────────────────────────────
echo ""
echo "② Starting Frontend (Python HTTP on :5500)…"
cd "$ROOT_DIR/frontend"
python3 serve.py &
FRONTEND_PID=$!
echo "  ✓ Frontend PID: $FRONTEND_PID"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🎬 Frontend:  http://localhost:5500"
echo "  ⚡ API:       http://localhost:8000/api"
echo "  📚 API Docs:  http://localhost:8000/api/docs"
echo "  🔑 Admin:     admin@ottplatform.com / Admin@123"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Press Ctrl+C to stop both servers"
echo ""

trap "echo ''; echo 'Stopping servers…'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

wait $BACKEND_PID $FRONTEND_PID
