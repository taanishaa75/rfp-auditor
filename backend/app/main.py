import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.models import rfp as rfp_models  # noqa: F401 -- ensures models are registered
from app.routers import rfp as rfp_router

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Intelligent RFP Risk & Compliance Auditor",
    description="Extracts budget/timeline/penalty/skill requirements from RFPs, scores compliance risk, and recommends mitigations.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rfp_router.router)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "ok", "mock_llm": settings.use_mock_llm}
