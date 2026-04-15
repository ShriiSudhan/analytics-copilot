"""
AGENT STEP 1: Intent Understanding

Converts a natural language question into a structured intent object.
This is the "understanding" phase - before any SQL is generated.

Why this matters:
- Downstream steps are parameterized by intent, not raw text
- We can validate intent before expensive SQL generation
- Intent drives the insight generation prompt
"""
import json
import logging
from typing import Dict, Any, List

from app.utils.llm_client import get_llm_client

logger = logging.getLogger(__name__)

INTENT_SYSTEM_PROMPT = """You are a business analytics intent classifier for a technology sales company.

Your job is to analyze a user's business question and extract structured intent.

ALWAYS respond with valid JSON only. No explanation, no markdown, just the JSON object.

Output this exact JSON schema:
{
  "intent": string,           // e.g., "revenue_analysis", "product_comparison", "trend_analysis", 
                              //        "regional_breakdown", "anomaly_detection", "top_n_query",
                              //        "rep_performance", "channel_analysis", "profitability"
  "time_scope": string,       // "all_time", "this_year", "last_year", "this_quarter", "last_quarter",
                              //  "this_month", "last_month", "last_n_months:N", "year:YYYY", "month:YYYY-MM"
  "dimensions": [string],     // grouping fields: ["region", "product", "category", "channel", "sales_rep", "country", "date"]
  "metrics": [string],        // ["revenue", "profit", "quantity", "profit_margin", "avg_order_value", "discount_pct"]
  "filters": {                // optional WHERE conditions
    "region": string or null,
    "product": string or null,
    "category": string or null,
    "channel": string or null,
    "country": string or null
  },
  "question_type": string,    // "ranking", "comparison", "trend", "summary", "anomaly", "breakdown"
  "limit_n": number or null,  // for "top N" queries
  "complexity": string        // "simple", "medium", "complex"
}
"""

INTENT_USER_TEMPLATE = """Analyze this business question and extract structured intent:

Question: "{question}"

{memory_context}

Return JSON only."""


def understand_intent(
    question: str,
    memory_context: str = ""
) -> Dict[str, Any]:
    """
    Step 1: Parse natural language question into structured intent.
    
    Args:
        question: The user's natural language question
        memory_context: Optional summary of previous questions in session
    
    Returns:
        Structured intent dict with intent type, dimensions, metrics, etc.
    """
    llm = get_llm_client()
    
    user_prompt = INTENT_USER_TEMPLATE.format(
        question=question,
        memory_context=f"Previous context: {memory_context}" if memory_context else ""
    )
    
    logger.info(f"[Intent] Analyzing: '{question}'")
    
    raw_response = llm.complete(
        system_prompt=INTENT_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.0,  # Deterministic for classification
        max_tokens=500,
        expect_json=True,
    )
    
    intent = llm.parse_json(raw_response)
    
    # Apply defaults for missing fields
    intent.setdefault('intent', 'general_analysis')
    intent.setdefault('time_scope', 'all_time')
    intent.setdefault('dimensions', [])
    intent.setdefault('metrics', ['revenue'])
    intent.setdefault('filters', {})
    intent.setdefault('question_type', 'summary')
    intent.setdefault('limit_n', None)
    intent.setdefault('complexity', 'medium')
    
    # Clean up null filters
    intent['filters'] = {k: v for k, v in intent.get('filters', {}).items() if v}
    
    logger.info(f"[Intent] Classified as: {intent['intent']} | scope: {intent['time_scope']} | type: {intent['question_type']}")
    
    return intent
