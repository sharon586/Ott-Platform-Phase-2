#  ArcticStream — OTT Streaming Platform

> **Full-stack OTT platform** simulating how Netflix/Amazon Prime work internally —
> with JWT authentication, API key management, subscription tiers, and secure streaming.

---

## Project Overview

| Layer | Technology |
|-------|-----------|
| **Frontend** | HTML5 · CSS3 (Arctic Blue & Teal design system) · Vanilla JS |
| **Backend** | FastAPI (Python 3.10+) · JWT Auth · REST APIs |
| **Database** | PostgreSQL · SQLAlchemy ORM |
| **Security** | JWT tokens · SHA-256 hashed API keys · CORS · bcrypt |
| **Streaming** | HTTP Range Requests · FastAPI StreamingResponse |

---

##  Project Structure

```
ott-platform/
├── backend/
│   ├── core/
│   │   ├── config.py          # Pydantic settings (env vars)
│   │   ├── database.py        # SQLAlchemy engine + session
│   │   ├── security.py        # JWT, password hashing, API key generation
│   │   └── deps.py            # FastAPI dependency injectors
│   ├── models/
│   │   └── models.py          # All SQLAlchemy ORM models
│   ├── routers/
│   │   ├── auth.py            # /auth/* — register, login, refresh, me
│   │   ├── subscription.py    # /subscription/* — plans, subscribe, cancel
│   │   ├── api_keys.py        # /api-keys/* — generate, list, revoke
│   │   ├── content.py         # /content/* — list, get, upload (admin)
│   │   ├── stream.py          # /stream/* — video + music streaming
│   │   ├── profile.py         # /profile/* — history, favorites
│   │   └── admin.py           # /admin/* — stats, users, content mgmt
│   ├── schemas/
│   │   └── schemas.py         # Pydantic request/response models
│   ├── media/                 # Media files (auto-created)
│   │   ├── videos/
│   │   ├── music/
│   │   └── thumbnails/
│   ├── main.py                # FastAPI app, CORS, startup
│   ├── start.py               # Interactive setup + launch script
│   ├── requirements.txt
│   ├── .env.example
│   └── .env                   # Your local config (git-ignored)
│
├── frontend/
│   ├── css/
│   │   └── style.css          # Arctic Blue & Teal design system
│   ├── js/
│   │   └── api.js             # API client, Auth helpers, toast, navbar
│   ├── pages/
│   │   ├── login.html         # Sign in
│   │   ├── register.html      # Create account
│   │   ├── dashboard.html     # Home dashboard
│   │   ├── browse.html        # Content browser with filters
│   │   ├── video-player.html  # Secure video player
│   │   ├── music-player.html  # Music player with album art
│   │   ├── subscription.html  # Plan selection & management
│   │   ├── profile.html       # Profile, history, favorites, API keys
│   │   └── admin.html         # Admin: upload, manage content & users
│   ├── index.html             # Landing page
│   └── serve.py               # Python dev server
│
├── start.sh                   # Linux/Mac: launch both servers
├── start_backend.bat          # Windows: launch backend
└── start_frontend.bat         # Windows: launch frontend
```

---

##  Prerequisites

- **Python 3.10+** — [python.org](https://python.org)
- **PostgreSQL 13+** — [postgresql.org](https://postgresql.org)
- A running PostgreSQL instance with a database created

---

##  Quick Start

### Step 1 — Create the database

```sql
-- In psql or pgAdmin
CREATE DATABASE ott_platform;
```

### Step 2 — Configure environment

```bash
cd backend
cp .env.example .env
```

Edit `backend/.env`:
```env
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/ott_platform
SECRET_KEY=your-super-secret-key-minimum-32-characters-here
ADMIN_EMAIL=admin@ottplatform.com
ADMIN_PASSWORD=Admin@123
```

### Step 3 — Launch

**Windows (two terminals):**
```bat
# Terminal 1
start_backend.bat

# Terminal 2
start_frontend.bat
```

**Linux / Mac (single command):**
```bash
chmod +x start.sh
./start.sh
```

**Manual (any OS):**
```bash
# Terminal 1 — Backend
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend
cd frontend
python serve.py        # or: python3 serve.py
```

### Step 4 — Open the app

| URL | Description |
|-----|-------------|
| `http://localhost:5500` | Landing page |
| `http://localhost:5500/pages/login.html` | Sign in |
| `http://localhost:8000/api/docs` | Swagger API docs |
| `http://localhost:8000/api/redoc` | ReDoc API docs |

---

##  Default Admin Credentials

```
Email:    admin@ottplatform.com
Password: Admin@123
```

The admin account is created automatically on first startup.

---

## Modules Implemented

### 1️ Authentication & Authorization
- `POST /api/auth/register` — Signup with password strength validation
- `POST /api/auth/login` — Returns JWT access + refresh tokens
- `POST /api/auth/refresh` — Refresh expired access tokens
- `GET  /api/auth/me` — Get current user profile
- `PUT  /api/auth/me` — Update profile (name, avatar)

### 2️ Subscription & Plans
- Free / Basic / Premium tiers with plan hierarchy enforcement
- `GET  /api/subscription/plans` — List all plans with features + pricing
- `GET  /api/subscription/my` — Current user's subscription
- `POST /api/subscription/subscribe` — Subscribe (with duration)
- `POST /api/subscription/cancel` — Downgrade to free
- Server-side expiry checking on every stream request

### 3️ API Key Management
- `POST /api/api-keys/generate` — Generate named API key (returned raw once only)
- `GET  /api/api-keys/` — List user's keys (prefix + metadata, never raw)
- `DELETE /api/api-keys/{id}` — Revoke a key
- Keys are SHA-256 hashed before storage
- Max 5 active keys per user; 30-day default expiry

### 4️ Video & Music Streaming
- `GET /api/stream/video/{id}` — Secure video stream (requires JWT + API key)
- `GET /api/stream/music/{id}` — Secure audio stream (requires JWT + API key)
- `PUT /api/stream/progress` — Save playback progress
- HTTP Range Request support for seeking/buffering
- Validates plan access before streaming

### 5️ Content Management (Admin)
- `POST /api/content/upload` — Upload media file + thumbnail (multipart)
- `GET  /api/content/` — List content with filters (type, genre, plan)
- `PUT  /api/content/{id}` — Update title, status, plan requirement
- `DELETE /api/content/{id}` — Soft-disable content

### 6️ User Profile
- `GET /api/profile/history` — Watch history with progress
- `DELETE /api/profile/history/{id}` — Remove history item
- `GET /api/profile/favorites` — Saved favorites
- `POST /api/profile/favorites/{content_id}` — Add favorite
- `DELETE /api/profile/favorites/{content_id}` — Remove favorite

### 7️ Frontend Pages
| Page | File | Description |
|------|------|-------------|
| Landing | `index.html` | Marketing page with feature overview |
| Login | `pages/login.html` | Split-screen auth form |
| Register | `pages/register.html` | Signup with password strength meter |
| Dashboard | `pages/dashboard.html` | Hero, stats, continue watching, featured |
| Browse | `pages/browse.html` | Filter by type, genre, plan with search |
| Video Player | `pages/video-player.html` | HTML5 video with secure fetch + progress |
| Music Player | `pages/music-player.html` | Custom audio player with spinning art |
| Subscription | `pages/subscription.html` | Plan cards with duration selector |
| Profile | `pages/profile.html` | History, favorites, API key management |
| Admin | `pages/admin.html` | Upload, content table, user management |

### 8️ Security
- `bcrypt` password hashing via passlib
- JWT HS256 tokens (access: 60min, refresh: 7 days)
- API keys hashed with SHA-256 — raw key shown once
- CORS middleware configured
- Environment variables for all secrets via `.env`
- Plan enforcement at the API level (not just UI)
- Admin role check on all admin endpoints

### 9️ Error Handling
- Global exception handler in FastAPI
- Proper HTTP status codes (400, 401, 403, 404, 422, 500)
- Pydantic validation errors with descriptive messages
- Frontend toast notifications for all errors
- Auto token refresh on 401 responses
- Form field-level validation on register page

---

##  How Streaming Security Works

```
Browser                       FastAPI Backend
  │                               │
  │── GET /api/stream/video/42 ──>│
  │   Authorization: Bearer <JWT> │
  │   X-API-Key: ott_xxxxx…      │
  │                               │── Verify JWT (signature, expiry)
  │                               │── Hash API key, lookup in DB
  │                               │── Check API key belongs to JWT user
  │                               │── Check user's subscription plan
  │                               │── Check content plan requirement
  │                               │── If all pass → StreamingResponse
  │<── 206 Partial Content ───────│   (with Range support)
  │    video bytes…               │
```

---

##  Design System

**Palette:** Arctic Deep Navy (`#020b14`) → Teal Glow (`#2dd4bf`) → Ice Blue (`#38bdf8`)

- CSS custom properties (`--arctic-*`, `--teal-*`, `--ice-*`)
- `Space Grotesk` for headings, `Inter` for body
- Glass morphism cards with `backdrop-filter: blur`
- Subtle grid background, teal glow radials
- Smooth hover transitions on all interactive elements
- Fully responsive (mobile-first breakpoints)

---

##  Testing the API

Open `http://localhost:8000/api/docs` (Swagger UI) to test all endpoints interactively.

**Quick test flow:**
1. `POST /api/auth/register` → create account
2. `POST /api/auth/login` → get `access_token`
3. Click "Authorize" → paste `Bearer <access_token>`
4. `POST /api/api-keys/generate` → get raw API key
5. `GET /api/content/` → list content
6. `GET /api/stream/video/{id}` (with `X-API-Key` header) → stream!

---

##  Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://...` | PostgreSQL connection string |
| `SECRET_KEY` | *(required)* | JWT signing key (32+ chars) |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `API_KEY_EXPIRE_DAYS` | `30` | API key validity period |
| `MEDIA_BASE_PATH` | `./media` | Path to store uploaded files |
| `ADMIN_EMAIL` | `admin@ottplatform.com` | Auto-created admin email |
| `ADMIN_PASSWORD` | `Admin@123` | Auto-created admin password |

---

##  Database Schema

```
users ──────────────────────────────────────────
  id, email, username, full_name, hashed_password
  role (user/admin), is_active, avatar_url

subscriptions ──────────────────────────────────
  user_id → users.id
  plan (free/basic/premium), is_active
  started_at, expires_at

api_keys ───────────────────────────────────────
  user_id → users.id
  key_prefix, hashed_key, name
  is_active, expires_at, last_used_at

content ─────────────────────────────────────────
  title, description, content_type (movie/series/music)
  status (active/disabled), file_path, thumbnail_path
  duration_seconds, genre, artist, director
  required_plan, view_count

watch_history ──────────────────────────────────
  user_id → users.id, content_id → content.id
  watched_at, progress_seconds, completed

favorites ──────────────────────────────────────
  user_id → users.id, content_id → content.id
  added_at
```

---

##  Known Limitations & Notes

1. **Media files in demo**: The platform needs actual video/audio files uploaded by an admin.
   Use the Admin panel to upload `.mp4`, `.mp3` etc. files.

2. **Streaming approach**: For this educational project, the frontend fetches the full media
   file via `fetch()` with auth headers and creates a blob URL. A production platform would
   use a service worker or HLS/DASH with token-signed URLs.

3. **HTTPS in production**: Always deploy behind HTTPS (Nginx + Let's Encrypt). JWT and
   API keys must travel over TLS only.

4. **PostgreSQL required**: SQLite is not supported due to `ARRAY` and concurrent access patterns.

---

*Built as an educational full-stack assignment demonstrating real-world OTT platform architecture.*
