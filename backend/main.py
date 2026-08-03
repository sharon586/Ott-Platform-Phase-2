from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os, logging

from core.config import settings
from core.database import Base, engine, SessionLocal
from core.security import hash_password
from models.models import User, Subscription, PlanType, UserRole
from routers import (
    auth,
    subscription,
    api_keys,
    content,
    stream,
    profile,
    admin,
    reports,
    email,
)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == settings.ADMIN_EMAIL).first():
            admin_user = User(
                email=settings.ADMIN_EMAIL,
                username="admin",
                full_name="Platform Admin",
                hashed_password=hash_password(settings.ADMIN_PASSWORD),
                role=UserRole.admin,
            )
            db.add(admin_user)
            db.flush()
            db.add(Subscription(user_id=admin_user.id, plan=PlanType.premium, is_active=True))
            db.commit()
            logger.info(f"✓ Admin seeded: {settings.ADMIN_EMAIL}")
        else:
            logger.info(f"✓ Admin exists: {settings.ADMIN_EMAIL}")
    except Exception as e:
        db.rollback()
        logger.error(f"DB seed error: {e}")
    finally:
        db.close()


init_db()

app = FastAPI(
    title="OTT Streaming Platform API",
    description="Secure video & music streaming platform with JWT + API key authentication",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Range", "Accept-Ranges", "Content-Length", "Content-Disposition"],
)

os.makedirs(settings.MEDIA_BASE_PATH, exist_ok=True)
os.makedirs(os.path.join(settings.MEDIA_BASE_PATH, "thumbnails"), exist_ok=True)
os.makedirs(os.path.join(settings.MEDIA_BASE_PATH, "videos"), exist_ok=True)
os.makedirs(os.path.join(settings.MEDIA_BASE_PATH, "music"), exist_ok=True)

app.mount("/thumbnails", StaticFiles(directory=os.path.join(settings.MEDIA_BASE_PATH, "thumbnails")), name="thumbnails")

app.include_router(auth.router,         prefix="/api")
app.include_router(subscription.router, prefix="/api")
app.include_router(api_keys.router,     prefix="/api")
app.include_router(content.router,      prefix="/api")
app.include_router(stream.router,       prefix="/api")
app.include_router(profile.router,      prefix="/api")
app.include_router(admin.router,        prefix="/api")
app.include_router(reports.router,      prefix="/api")
app.include_router(email.router, prefix="/api")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "OTT Platform API v2", "database": "SQLite"}
