"""
AGENT STEP 2: SQL Generation

Converts structured intent + schema into safe, executable SQL.

Key design decisions:
1. We feed the LLM the EXACT schema (no hallucination of columns)
2. We include the intent object so SQL is purposeful
3. We validate before execution and retry once if invalid
4. Temperature = 0 for determinism (SQL should be repeatable)
"""
import logging
from typing import Dict, Any, Tuple

from app.utils.llm_client import get_llm_client
from app.utils.sql_validator import validate_sql, sanitize_sql
from app.models.database import SCHEMA_DESCRIPTION

logger = logging.getLogger(__name__)

SQL_SYSTEM_PROMPT = f"""You are an expert PostgreSQL analyst. Generate precise, optimized SQL queries.

DATABASE SCHEMA:
{SCHEMA_DESCRIPTION}

RULES (CRITICAL - follow exactly):
1. ONLY use the 'sales' table - no other tables exist
2. ONLY use columns listed in the schema above
3. Always alias aggregated columns with clear names (e.g., SUM(revenue) AS total_revenue)
4. For profit margin: ROUND((SUM(profit) / NULLIF(SUM(revenue), 0) * 100)::numeric, 2) AS profit_margin_pct
5. For time filtering, use PostgreSQL date functions
6. Include ORDER BY for all aggregation queries
7. Use LIMIT 100 for detail queries, LIMIT 20 for aggregations
8. Handle division by zero with NULLIF()
9. For year-over-year: use subqueries or CTEs with DATE_TRUNC
10. Return ONLY the SQL query - no explanation, no markdown, no backticks

COMMON PATTERNS:
- This year: WHERE EXTRACT(YEAR FROM date) = EXTRACT(YEAR FROM CURRENT_DATE)
- Last year: WHERE EXTRACT(YEAR FROM date) = EXTRACT(YEAR FROM CURRENT_DATE) - 1
- This quarter: WHERE date >= DATE_TRUNC('quarter', CURRENT_DATE) AND date < DATE_TRUNC('quarter', CURRENT_DATE) + INTERVAL '3 months'
- Last quarter: WHERE date >= DATE_TRUNC('quarter', CURRENT_DATE - INTERVAL '3 months') AND date < DATE_TRUNC('quarter', CURRENT_DATE)
- Last N months: WHERE date >= CURRENT_DATE - INTERVAL 'N months'
- Month-over-month trend: GROUP BY DATE_TRUNC('month', date) ORDER BY 1
"""

SQL_USER_TEMPLATE = """Generate a PostgreSQL SQL query for this analytics request.

USER QUESTION: {question}

STRUCTURED INTENT:
- Type: {intent_type}
- Time Scope: {time_scope}
- Group By: {dimensions}
- Metrics: {metrics}
- Filters: {filters}
- Question Type: {question_type}
- Limit N: {limit_n}

Generate the SQL query now:"""

RETRY_SQL_TEMPLATE = """The previous SQL had an issue: {error}

Fix and regenerate the SQL for:
Question: {question}
Intent: {intent}

Previous attempt:
{previous_sql}

Generate corrected SQL:"""


def generate_sql(
    question: str,
    intent: Dict[str, Any],
) -> Tuple[str, int]:
    """
    Step 2: Generate validated SQL from question + intent.
    
    Returns:
        (sql: str, attempt_count: int)
    
    Raises:
        ValueError: If SQL cannot be generated/validated after retries
    """
    llm = get_llm_client()
    
    user_prompt = SQL_USER_TEMPLATE.format(
        question=question,
        intent_type=intent.get('intent', 'analysis'),
        time_scope=intent.get('time_scope', 'all_time'),
        dimensions=', '.join(intent.get('dimensions', [])) or 'none specified',
        metrics=', '.join(intent.get('metrics', ['revenue'])),
        filters=str(intent.get('filters', {})) or 'none',
        question_type=intent.get('question_type', 'summary'),
        limit_n=intent.get('limit_n', 'not specified'),
    )
    
    logger.info(f"[SQL] Generating SQL for intent: {intent.get('intent')}")
    
    # First attempt
    raw_sql = llm.complete(
        system_prompt=SQL_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.0,
        max_tokens=800,
        expect_json=False,
    )
    
    sql = sanitize_sql(raw_sql)
    is_valid, error = validate_sql(sql)
    
    if is_valid:
        logger.info(f"[SQL] Generated on first attempt: {sql[:100]}...")
        return sql, 1
    
    # Retry with error context
    logger.warning(f"[SQL] Validation failed: {error}. Retrying...")
    
    retry_prompt = RETRY_SQL_TEMPLATE.format(
        error=error,
        question=question,
        intent=str(intent),
        previous_sql=sql,
    )
    
    raw_sql_retry = llm.complete(
        system_prompt=SQL_SYSTEM_PROMPT,
        user_prompt=retry_prompt,
        temperature=0.1,
        max_tokens=800,
        expect_json=False,
    )
    
    sql_retry = sanitize_sql(raw_sql_retry)
    is_valid_retry, error_retry = validate_sql(sql_retry)
    
    if is_valid_retry:
        logger.info(f"[SQL] Generated on retry: {sql_retry[:100]}...")
        return sql_retry, 2
    
    # If still invalid, fall back to a safe template query
    logger.error(f"[SQL] Retry also failed: {error_retry}. Using fallback.")
    fallback_sql = _generate_fallback_sql(intent)
    return fallback_sql, -1  # -1 signals we used fallback


def _generate_fallback_sql(intent: Dict[str, Any]) -> str:
    """
    Safe fallback SQL when LLM generation fails.
    Generates a basic aggregation based on intent dimensions.
    """
    dimensions = intent.get('dimensions', [])
    valid_dims = [d for d in dimensions if d in 
                  {'region', 'product', 'category', 'channel', 'country', 'sales_rep'}]
    
    if not valid_dims:
        # Most basic: total summary
        return """SELECT 
            COUNT(*) as total_transactions,
            SUM(revenue) as total_revenue,
            SUM(profit) as total_profit,
            ROUND(AVG(profit/NULLIF(revenue,0)*100)::numeric, 2) as avg_profit_margin_pct
        FROM sales 
        LIMIT 1"""
    
    group_by = ', '.join(valid_dims)
    return f"""SELECT 
        {group_by},
        COUNT(*) as transactions,
        ROUND(SUM(revenue)::numeric, 2) as total_revenue,
        ROUND(SUM(profit)::numeric, 2) as total_profit,
        ROUND(AVG(profit/NULLIF(revenue,0)*100)::numeric, 2) as profit_margin_pct
    FROM sales 
    GROUP BY {group_by}
    ORDER BY total_revenue DESC
    LIMIT 20"""
