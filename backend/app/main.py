"""
Savaş Simülasyonu Backend - FastAPI
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.api.simulate import router as simulate_router

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Savaş Simülasyonu Backend başlatıldı")
    logger.info("UE Remote Control URL: %s", os.getenv("UE_REMOTE_CONTROL_URL", "http://localhost:30010"))
    logger.info("Anthropic API key: %s", "var" if os.getenv("ANTHROPIC_API_KEY") else "YOK - vision devre dışı")
    yield
    logger.info("Backend kapatıldı")


app = FastAPI(
    title="Savaş Simülasyonu API",
    description="Harita → Claude Vision → Unreal Engine pipeline",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - frontend'in erişebilmesi için
allowed_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(simulate_router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "war-sim-backend"}


@app.get("/")
async def root():
    return {
        "service": "Savaş Simülasyonu Backend",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "simulate": "POST /api/simulate",
        },
    }
