"""
Pydantic models for API request/response validation.
These enforce structured outputs throughout the system.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500, description="Natural language business question")
    session_id: Optional[str] = Field(default="default", description="Session ID for memory")
    show_reasoning: Optional[bool] = Field(default=False, description="Include reasoning steps in response")


class AnomalyInfo(BaseModel):
    detected: bool
    description: Optional[str] = None
    severity: Optional[str] = None  # low, medium, high


class SupportingMetric(BaseModel):
    label: str
    value: Any
    unit: Optional[str] = None
    change_pct: Optional[float] = None  # % change vs prior period if available


class ReasoningStep(BaseModel):
    step: int
    name: str
    description: str
    status: str  # success, warning, error


class AnalyticsResponse(BaseModel):
    """
    The structured output returned to the frontend.
    Every field has a clear purpose in the UI.
    """
    # Core insight
    intent: str = Field(description="What the user was asking about")
    insight: str = Field(description="The main finding in 1-2 sentences")
    
    # Supporting data
    supporting_metrics: List[SupportingMetric] = Field(description="Key numbers backing the insight")
    data_table: Optional[List[Dict[str, Any]]] = Field(default=None, description="Raw query results")
    
    # Reasoning
    possible_reason: str = Field(description="Hypothesis for why this pattern exists")
    suggested_action: str = Field(description="Actionable recommendation based on the insight")
    
    # Transparency
    generated_sql: Optional[str] = Field(default=None, description="The SQL that was executed")
    reasoning_steps: Optional[List[ReasoningStep]] = Field(default=None)
    
    # Anomaly detection
    anomaly: Optional[AnomalyInfo] = Field(default=None)
    
    # Meta
    rows_analyzed: int = Field(default=0)
    query_time_ms: Optional[float] = None
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Memory context
    related_past_queries: Optional[List[str]] = Field(default=None)


class HealthResponse(BaseModel):
    status: str
    database: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    fallback_insight: Optional[str] = None
