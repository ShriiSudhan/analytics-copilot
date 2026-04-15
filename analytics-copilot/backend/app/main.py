"""
Agentic Analytics Copilot - FastAPI Application

Entry point for the backend service.
Run with: uvicorn app.main:app --reload --port 8000
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("🚀 Starting Agentic Analytics Copilot...")
    
    # Initialize database tables
    try:
        from app.models.database import init_db
        init_db()
        logger.info("✅ Database initialized")
    except Exception as e:
        logger.error(f"❌ Database init failed: {e}")
    
    # Warm up LLM client
    try:
        from app.utils.llm_client import get_llm_client
        client = get_llm_client()
        mode = "mock" if client.mock_mode else f"OpenAI ({client.model})"
        logger.info(f"✅ LLM Client ready [{mode}]")
    except Exception as e:
        logger.error(f"❌ LLM init failed: {e}")
    
    yield
    
    logger.info("👋 Shutting down...")


app = FastAPI(
    title="Agentic Analytics Copilot",
    description="AI-powered analytics agent that turns natural language into business insights",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
from app.routes.analytics import router as analytics_router
app.include_router(analytics_router, prefix="/api", tags=["analytics"])


@app.get("/")
async def root():
    return {
        "service": "Agentic Analytics Copilot",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }
