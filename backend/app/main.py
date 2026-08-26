"""FastAPI application entrypoint."""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    audit, auth, consultations, departments, doctors, patients, roles, schedules, users, workbench,
)
from app.core.config import settings
from app.core.db import Base, SessionLocal, engine
from app.models import *  # noqa: F401,F403 - register all tables
from app.seed import seed

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="rutaiHospital Admin API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev; tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth.router, roles.router, users.router,
    departments.router, doctors.router, patients.router,
    schedules.router, consultations.router, workbench.router,
    audit.router,
):
    app.include_router(router, prefix="/api/v1")


@app.on_event("startup")
def on_startup() -> None:
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed(db)
        logger.info("Tables ensured and seed applied.")
