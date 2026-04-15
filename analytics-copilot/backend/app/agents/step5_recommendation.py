"""
AGENT STEP 5: Recommendation Generation

Generates contextual business recommendations based on the full analysis pipeline.

This step has access to:
- Original question
- Intent classification
- Data results
- Insights from Step 4
- Anomaly detection results

It synthesizes all of this into actionable next steps.
"""
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


# Rule-based recommendation templates for common patterns
# These supplement LLM-generated recommendations with business logic
RECOMMENDATION_RULES = [
    {
        'condition': lambda intent, anomaly: anomaly and anomaly.get('severity') == 'high',
        'template': "⚠️ HIGH PRIORITY: {anomaly_desc} Investigate this anomaly immediately — check for data quality issues, unusual promotions, or external market events.",
    },
    {
        'condition': lambda intent, anomaly: intent.get('intent') == 'rep_performance',
        'template': "📊 Share this performance data in your next sales team meeting. Top performers' tactics should be documented and shared as best practices.",
    },
    {
        'condition': lambda intent, anomaly: intent.get('intent') == 'trend_analysis',
        'template': "📈 Set up automated alerts for when this metric deviates more than 15% from the rolling 3-month average.",
    },
    {
        'condition': lambda intent, anomaly: 'profit' in intent.get('metrics', []) or intent.get('intent') == 'profitability',
        'template': "💰 Review pricing strategy and cost structure for low-margin segments. Consider volume-based pricing for high-quantity, low-margin transactions.",
    },
    {
        'condition': lambda intent, anomaly: intent.get('intent') == 'regional_breakdown',
        'template': "🌍 Create region-specific playbooks based on top-performing regions. Low-performing regions may benefit from targeted campaigns or resource reallocation.",
    },
]


def build_recommendation(
    question: str,
    intent: Dict[str, Any],
    insight_data: Dict[str, Any],
    anomaly_info: Optional[Dict[str, Any]],
    results: List[Dict[str, Any]],
) -> str:
    """
    Step 5: Generate a final, actionable recommendation.
    
    Combines:
    1. LLM-generated suggestion from Step 4
    2. Rule-based business logic
    3. Anomaly urgency signals
    
    Returns:
        Final recommendation string (may be multi-part)
    """
    parts = []
    
    # Start with LLM suggestion from Step 4
    llm_suggestion = insight_data.get('suggested_action', '')
    if llm_suggestion:
        parts.append(llm_suggestion)
    
    # Apply rule-based enhancements
    for rule in RECOMMENDATION_RULES:
        try:
            if rule['condition'](intent, anomaly_info):
                template = rule['template']
                # Format with anomaly description if available
                if '{anomaly_desc}' in template and anomaly_info:
                    anomaly_desc = anomaly_info.get('description', 'An anomaly was detected.')
                    template = template.replace('{anomaly_desc}', anomaly_desc)
                elif '{anomaly_desc}' in template:
                    continue  # Skip if no anomaly to describe
                
                rule_text = template
                # Avoid duplicate recommendations
                if rule_text not in parts:
                    parts.append(rule_text)
                break  # Only apply first matching rule to avoid noise
        except Exception:
            continue
    
    # Add data-driven recommendation if results are meaningful
    data_recommendation = _data_driven_recommendation(results, intent)
    if data_recommendation:
        parts.append(data_recommendation)
    
    if not parts:
        return "Review the analysis results above and consider sharing with relevant stakeholders."
    
    # Return primary recommendation (first one), with context
    return parts[0]


def _data_driven_recommendation(
    results: List[Dict[str, Any]],
    intent: Dict[str, Any],
) -> Optional[str]:
    """
    Generate recommendations directly from data patterns without LLM.
    Simple heuristics that catch obvious business insights.
    """
    if not results or len(results) < 2:
        return None
    
    # Look for revenue columns
    revenue_col = None
    for col in ['total_revenue', 'revenue', 'avg_revenue']:
        if col in results[0]:
            revenue_col = col
            break
    
    if not revenue_col:
        return None
    
    values = [r.get(revenue_col, 0) for r in results if isinstance(r.get(revenue_col), (int, float))]
    if not values or len(values) < 2:
        return None
    
    # Check for high concentration (Pareto principle)
    total = sum(values)
    if total > 0:
        top_val = max(values)
        top_pct = top_val / total
        
        if top_pct > 0.5:
            # Find the top item's label
            label_cols = ['region', 'product', 'category', 'channel', 'country']
            top_row = next((r for r in results if r.get(revenue_col) == top_val), {})
            label = None
            for lc in label_cols:
                if lc in top_row:
                    label = f"{lc} '{top_row[lc]}'"
                    break
            
            if label:
                return (f"The {label} represents {top_pct*100:.0f}% of total revenue — "
                        f"this concentration creates business risk. Diversification strategy recommended.")
    
    return None
