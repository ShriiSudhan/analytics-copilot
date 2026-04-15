"""
AGENT STEP 3: Data Retrieval

Executes validated SQL against the database and handles result processing.

Features:
- Execution time tracking
- Result serialization (dates, decimals → JSON-safe)
- Empty result handling with fallback queries
- Row count limiting to prevent UI overload
"""
import logging
import time
from typing import List, Dict, Any, Tuple, Optional
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.utils.sql_validator import validate_results

logger = logging.getLogger(__name__)

MAX_DISPLAY_ROWS = 100  # Max rows sent to frontend table
MAX_ANALYSIS_ROWS = 500  # Max rows for insight generation


def execute_query(
    db: Session,
    sql: str,
) -> Tuple[List[Dict[str, Any]], float, str]:
    """
    Step 3: Execute SQL and return results.
    
    Returns:
        (results: list of dicts, execution_time_ms: float, status: str)
    
    Raises:
        RuntimeError: If query execution fails
    """
    logger.info(f"[Data] Executing query...")
    
    start_time = time.time()
    
    try:
        result = db.execute(text(sql))
        rows = result.fetchall()
        columns = list(result.keys())
        
        execution_time_ms = (time.time() - start_time) * 1000
        
        # Convert rows to dicts with JSON-safe types
        records = []
        for row in rows:
            record = {}
            for col, val in zip(columns, row):
                record[col] = _serialize_value(val)
            records.append(record)
        
        logger.info(f"[Data] Retrieved {len(records)} rows in {execution_time_ms:.0f}ms")
        
        # Validate results for usefulness
        status, should_retry = validate_results(records, question="")
        
        if status == 'empty':
            logger.warning("[Data] Query returned no results")
        
        return records, execution_time_ms, status
        
    except Exception as e:
        execution_time_ms = (time.time() - start_time) * 1000
        logger.error(f"[Data] Query execution failed: {e}")
        raise RuntimeError(f"Query execution failed: {str(e)}")


def execute_with_fallback(
    db: Session,
    sql: str,
    fallback_sql: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], float, str, str]:
    """
    Execute query with automatic fallback if empty results.
    
    Returns:
        (results, time_ms, status, sql_used)
    """
    results, exec_time, status = execute_query(db, sql)
    
    if status == 'empty' and fallback_sql:
        logger.info("[Data] Primary query empty, trying fallback...")
        results_fb, time_fb, status_fb = execute_query(db, fallback_sql)
        if results_fb:
            return results_fb, exec_time + time_fb, status_fb, fallback_sql
    
    return results, exec_time, status, sql


def get_context_stats(db: Session) -> Dict[str, Any]:
    """
    Get high-level database stats to give the LLM context
    for insight generation.
    """
    try:
        stats = {}
        
        # Date range
        result = db.execute(text(
            "SELECT MIN(date) as min_date, MAX(date) as max_date, COUNT(*) as total_records FROM sales"
        )).fetchone()
        stats['date_range'] = f"{result[0]} to {result[1]}"
        stats['total_records'] = int(result[2])
        
        # Overall totals
        result = db.execute(text(
            "SELECT SUM(revenue) as total_rev, SUM(profit) as total_profit FROM sales"
        )).fetchone()
        stats['total_revenue'] = float(result[0] or 0)
        stats['total_profit'] = float(result[1] or 0)
        
        return stats
    except Exception as e:
        logger.warning(f"[Data] Could not get context stats: {e}")
        return {}


def _serialize_value(val: Any) -> Any:
    """Convert database types to JSON-serializable Python types."""
    if val is None:
        return None
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, float):
        # Round floats to 2 decimal places for readability
        return round(val, 2)
    return val


def format_results_for_display(
    results: List[Dict[str, Any]],
    max_rows: int = MAX_DISPLAY_ROWS,
) -> List[Dict[str, Any]]:
    """Trim results for frontend display."""
    return results[:max_rows]


def summarize_results_for_llm(
    results: List[Dict[str, Any]],
    max_rows: int = 20,
) -> str:
    """
    Create a compact text representation of results for the LLM insight step.
    We don't send all 500 rows to the LLM - just a meaningful sample.
    """
    if not results:
        return "No data returned."
    
    sample = results[:max_rows]
    
    lines = []
    if sample:
        headers = list(sample[0].keys())
        lines.append(" | ".join(headers))
        lines.append("-" * len(lines[0]))
        for row in sample:
            lines.append(" | ".join(str(row.get(h, '')) for h in headers))
    
    if len(results) > max_rows:
        lines.append(f"... ({len(results) - max_rows} more rows)")
    
    return "\n".join(lines)
