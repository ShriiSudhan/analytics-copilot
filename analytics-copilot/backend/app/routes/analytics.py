"""
FastAPI Routes - HTTP endpoints for the analytics copilot.

Endpoints:
  POST /api/query    - Main analytics query endpoint
  GET  /api/health   - Health check
  GET  /api/history  - Get query history for a session
  DELETE /api/history - Clear session history
"""
import uuid
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.agents.orchestrator import AnalyticsOrchestrator
from app.models.schemas import QueryRequest, AnalyticsResponse, HealthResponse, ErrorResponse
from app.models.database import get_session_factory, QueryMemory

logger = logging.getLogger(__name__)

router = APIRouter()


def get_db():
    """Dependency injection for database session."""
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/query", response_model=AnalyticsResponse)
async def analytics_query(
    request: QueryRequest,
    db: Session = Depends(get_db),
):
    """
    Main endpoint: Natural language question → Analytics insights.
    
    The orchestrator runs the full 5-step pipeline:
    1. Intent understanding
    2. SQL generation
    3. Data retrieval
    4. Insight generation
    5. Recommendation
    """
    # Generate session ID if not provided
    session_id = request.session_id or str(uuid.uuid4())
    
    logger.info(f"[API] Query received: '{request.question}' session={session_id}")
    
    orchestrator = AnalyticsOrchestrator(db)
    
    response = await orchestrator.run(
        question=request.question,
        session_id=session_id,
        show_reasoning=request.show_reasoning or False,
    )
    
    return response


@router.get("/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """Check if the API and database are operational."""
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
        
        # Get record count for confirmation
        count = db.execute(text("SELECT COUNT(*) FROM sales")).scalar()
        db_status = f"connected ({count:,} records)"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return HealthResponse(
        status="ok",
        database=db_status,
        timestamp=datetime.utcnow(),
    )


@router.get("/history")
async def get_history(
    session_id: str = Query(default="default"),
    limit: int = Query(default=10, le=50),
    db: Session = Depends(get_db),
):
    """Get query history for a session."""
    try:
        history = (
            db.query(QueryMemory)
            .filter(QueryMemory.session_id == session_id)
            .order_by(QueryMemory.created_at.desc())
            .limit(limit)
            .all()
        )
        
        return {
            "session_id": session_id,
            "queries": [
                {
                    "id": h.id,
                    "question": h.user_question,
                    "intent": h.intent,
                    "insight": h.insight_summary,
                    "timestamp": h.created_at.isoformat() if h.created_at else None,
                }
                for h in history
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history")
async def clear_history(
    session_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    """Clear query history for a session."""
    try:
        deleted = db.query(QueryMemory).filter(
            QueryMemory.session_id == session_id
        ).delete()
        db.commit()
        return {"deleted": deleted, "session_id": session_id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schema")
async def get_schema():
    """Return the database schema for developer reference."""
    from app.models.database import SCHEMA_DESCRIPTION, VALID_PRODUCTS, VALID_REGIONS
    return {
        "schema": SCHEMA_DESCRIPTION,
        "valid_products": list(VALID_PRODUCTS),
        "valid_regions": list(VALID_REGIONS),
    }


@router.get("/suggestions")
async def get_suggestions():
    """Return example queries for the UI."""
    return {
        "suggestions": [
            "What are our top 5 products by revenue this year?",
            "Compare revenue across regions for 2024",
            "Show me month-over-month revenue trend for 2024",
            "Which sales rep generated the most profit last quarter?",
            "What's the profit margin by product category?",
            "Show revenue by channel (Online vs Retail vs Enterprise)",
            "Which region has the highest growth rate?",
            "Find products with declining revenue in 2024",
            "What's our average order value by region?",
            "Show me revenue anomalies in 2023",
        ]
    }
