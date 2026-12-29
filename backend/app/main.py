"""FastAPI application entrypoint for TestGenius AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal, init_db
from app.models import User
from app.routes import analysis, auth, automation_reports, testing
from app.utils.auth import hash_password


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        qa_user = db.query(User).filter(User.username == "qa_architect").first()
        if not qa_user:
            db.add(
                User(
                    username="qa_architect",
                    email="qa@testgenius.local",
                    full_name="Senior QA Engineer",
                    role="admin",
                    password_hash=hash_password("testgenius123"),
                )
            )
            db.commit()
        elif not qa_user.password_hash:
            qa_user.password_hash = hash_password("testgenius123")
            db.commit()
    finally:
        db.close()
    yield


app = FastAPI(
    title="TestGenius AI API",
    description="AI-Powered Multi-Agent Web Application Test Case Generator and Intelligent Software Testing Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(testing.router)
app.include_router(automation_reports.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}
