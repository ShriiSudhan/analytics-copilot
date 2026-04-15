"""
AGENT STEP 4: Insight Generation

Analyzes query results and generates human-readable business insights.

This is where the "AI analyst" behavior comes from:
- Identifies trends, patterns, and anomalies
- Calculates comparative metrics
- Generates natural language summaries
- Extracts key supporting metrics

Design: We give the LLM compact, structured data + business context
and ask for structured JSON output with specific insight fields.
"""
import json
import logging
from typing import Dict, Any, List, Optional

from app.utils.llm_client import get_llm_client
from app.agents.step3_data_retrieval import summarize_results_for_llm
from app.utils.anomaly_detector import detect_anomalies, detect_trend

logger = logging.getLogger(__name__)

INSIGHT_SYSTEM_PROMPT = """You are a senior business analyst at a technology company.
Your job is to analyze sales data and provide clear, actionable business insights.

ALWAYS respond with valid JSON in exactly this format:
{
  "insight": "2-3 sentence summary of the main finding. Be specific with numbers.",
  "possible_reason": "1-2 sentences on WHY this pattern exists. Use business logic.",
  "suggested_action": "1 specific, actionable recommendation for the business.",
  "key_metrics": [
    {"label": "metric name", "value": number_or_string, "unit": "USD|%|count|units", "change_pct": number_or_null}
  ]
}

ANALYSIS PRINCIPLES:
- Always mention specific numbers (don't be vague)
- Compare to averages or previous periods when data allows
- Identify the highest/lowest performers explicitly
- Flag if a number seems unusual
- Key metrics should have 2-5 entries, picking the most relevant numbers
- For financial values use USD, for ratios use %, for counts use "count"
- change_pct should reflect period-over-period change if calculable, else null
"""

INSIGHT_USER_TEMPLATE = """Analyze this business data and generate insights.

ORIGINAL QUESTION: {question}
ANALYSIS TYPE: {intent_type}

DATA RESULTS:
{data_summary}

ADDITIONAL CONTEXT:
- Database covers: {date_range}
- Total records in DB: {total_records:,}
- Overall business revenue: ${total_revenue:,.0f}

Generate the insight JSON now:"""


def generate_insights(
    question: str,
    intent: Dict[str, Any],
    results: List[Dict[str, Any]],
    context_stats: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Step 4: Analyze results and generate business insights.
    
    Args:
        question: Original user question
        intent: Structured intent from Step 1
        results: Query results from Step 3
        context_stats: Database-level statistics for context
    
    Returns:
        Dict with insight, possible_reason, suggested_action, key_metrics
    """
    if not results:
        return _empty_result_insight(question)
    
    llm = get_llm_client()
    
    # Prepare compact data summary for LLM (avoid token overflow)
    data_summary = summarize_results_for_llm(results, max_rows=25)
    
    # Enrich with statistical analysis before calling LLM
    enrichment = _compute_statistical_enrichment(results, intent)
    if enrichment:
        data_summary += f"\n\nSTATISTICAL SUMMARY:\n{enrichment}"
    
    user_prompt = INSIGHT_USER_TEMPLATE.format(
        question=question,
        intent_type=intent.get('intent', 'analysis'),
        data_summary=data_summary,
        date_range=context_stats.get('date_range', 'unknown'),
        total_records=context_stats.get('total_records', 0),
        total_revenue=context_stats.get('total_revenue', 0),
    )
    
    logger.info(f"[Insight] Generating insights for {len(results)} rows")
    
    raw_response = llm.complete(
        system_prompt=INSIGHT_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.3,  # Slightly creative for natural language
        max_tokens=800,
        expect_json=True,
    )
    
    try:
        insight_data = llm.parse_json(raw_response)
    except ValueError as e:
        logger.warning(f"[Insight] JSON parse failed, using fallback: {e}")
        return _fallback_insight(question, results)
    
    # Validate required fields
    _ensure_fields(insight_data)
    
    return insight_data


def _compute_statistical_enrichment(
    results: List[Dict[str, Any]],
    intent: Dict[str, Any],
) -> str:
    """
    Pre-compute statistics to help the LLM give better insights.
    This avoids the LLM having to do math (LLMs are bad at exact arithmetic).
    """
    if not results:
        return ""
    
    enrichments = []
    
    # Find primary numeric column
    numeric_cols = []
    for col in results[0].keys():
        if any(isinstance(row.get(col), (int, float)) for row in results[:5]):
            if col not in ('id', 'quantity'):  # Prefer financial metrics
                numeric_cols.append(col)
    
    if not numeric_cols:
        return ""
    
    primary_col = _pick_primary_metric(numeric_cols)
    values = [row.get(primary_col) for row in results if isinstance(row.get(primary_col), (int, float))]
    
    if not values:
        return ""
    
    total = sum(values)
    avg = total / len(values)
    max_val = max(values)
    min_val = min(values)
    
    # Find which row has max/min
    max_row = next((r for r in results if r.get(primary_col) == max_val), {})
    min_row = next((r for r in results if r.get(primary_col) == min_val), {})
    
    # Get identifying label
    label_col = _find_label_column(results[0])
    max_label = max_row.get(label_col, 'unknown') if label_col else 'unknown'
    min_label = min_row.get(label_col, 'unknown') if label_col else 'unknown'
    
    enrichments.append(f"Metric: {primary_col}")
    enrichments.append(f"Total: {total:,.2f}")
    enrichments.append(f"Average: {avg:,.2f}")
    enrichments.append(f"Highest: {max_val:,.2f} ({max_label})")
    enrichments.append(f"Lowest: {min_val:,.2f} ({min_label})")
    
    # Trend detection for time-series data
    if 'date' in (results[0].keys() if results else {}):
        trend_dir, slope = detect_trend(values)
        enrichments.append(f"Trend: {trend_dir} ({slope:+.1f}% per period)")
    
    # Concentration: what % does top item represent?
    if total > 0 and len(values) > 1:
        top_pct = (max_val / total) * 100
        enrichments.append(f"Top item concentration: {top_pct:.1f}% of total")
    
    return "\n".join(enrichments)


def _pick_primary_metric(cols: List[str]) -> str:
    """Pick the most meaningful metric column."""
    priority = ['total_revenue', 'revenue', 'total_profit', 'profit', 
                'profit_margin_pct', 'avg_revenue', 'avg_profit']
    for p in priority:
        if p in cols:
            return p
    return cols[0]


def _find_label_column(row: Dict[str, Any]) -> Optional[str]:
    """Find a string column to use as a label."""
    for col in ['region', 'product', 'category', 'channel', 'country', 'sales_rep']:
        if col in row:
            return col
    # Fall back to any string column
    for col, val in row.items():
        if isinstance(val, str):
            return col
    return None


def _ensure_fields(insight_data: Dict[str, Any]) -> None:
    """Ensure all required insight fields exist."""
    insight_data.setdefault('insight', 'Analysis complete. See supporting data for details.')
    insight_data.setdefault('possible_reason', 'Further investigation recommended to determine root cause.')
    insight_data.setdefault('suggested_action', 'Review the data and consult with your team.')
    insight_data.setdefault('key_metrics', [])


def _empty_result_insight(question: str) -> Dict[str, Any]:
    """Insight for when query returns no data."""
    return {
        'insight': f"No data found matching your query. The filters may be too specific or the time period has no records.",
        'possible_reason': "This could indicate a gap in the data, or the specific combination of filters has no matching records in the database.",
        'suggested_action': "Try broadening your query - remove specific filters or expand the time range.",
        'key_metrics': [{'label': 'Records Found', 'value': 0, 'unit': 'count', 'change_pct': None}]
    }


def _fallback_insight(question: str, results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Fallback insight when LLM parsing fails."""
    return {
        'insight': f"Query returned {len(results)} records. See the data table for details.",
        'possible_reason': "Unable to generate automated analysis. Please review the raw data.",
        'suggested_action': "Export the data table for further analysis in your BI tool.",
        'key_metrics': [{'label': 'Records', 'value': len(results), 'unit': 'count', 'change_pct': None}]
    }
