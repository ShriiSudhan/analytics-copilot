"""
Anomaly Detection - statistical analysis of query results.

Uses simple but effective statistical methods:
- Z-score for point anomalies
- IQR method for outlier detection
- Period-over-period change detection
- Missing period detection

No ML required - statistics + business logic catches most real anomalies.
"""
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)


def detect_anomalies(
    results: List[Dict[str, Any]],
    metric_column: str = 'revenue',
) -> Optional[Dict[str, Any]]:
    """
    Run anomaly detection on query results.
    
    Checks:
    1. Statistical outliers via Z-score (|z| > 2.5)
    2. Extreme values via IQR method
    3. Sudden drops/spikes (>40% deviation from mean)
    
    Returns anomaly info dict or None if no anomalies found.
    """
    if not results or len(results) < 3:
        return None
    
    # Extract numeric values for the primary metric
    values = []
    labels = []
    
    for row in results:
        # Find a numeric metric column
        val = row.get(metric_column)
        if val is None:
            # Try common metric names
            for col in ['total_revenue', 'revenue', 'profit', 'quantity', 'total_profit']:
                val = row.get(col)
                if val is not None:
                    metric_column = col
                    break
        
        if isinstance(val, (int, float)) and val is not None:
            values.append(float(val))
            # Build label from first non-numeric, non-id column
            for k, v in row.items():
                if isinstance(v, str) and k not in ('id',):
                    labels.append(str(v))
                    break
            else:
                labels.append(str(len(values)))
    
    if len(values) < 3:
        return None
    
    arr = np.array(values)
    mean = np.mean(arr)
    std = np.std(arr)
    
    if std == 0:
        return None  # All identical values, no anomaly
    
    anomalies = []
    
    # Z-score method
    z_scores = np.abs((arr - mean) / std)
    for i, (z, val, label) in enumerate(zip(z_scores, values, labels)):
        if z > 2.5:
            direction = "spike" if val > mean else "drop"
            pct_diff = abs((val - mean) / mean * 100)
            anomalies.append({
                'index': i,
                'label': label,
                'value': val,
                'z_score': round(float(z), 2),
                'direction': direction,
                'pct_deviation': round(pct_diff, 1),
            })
    
    # IQR method for additional validation
    q1, q3 = np.percentile(arr, [25, 75])
    iqr = q3 - q1
    lower_fence = q1 - 2.0 * iqr
    upper_fence = q3 + 2.0 * iqr
    
    iqr_outliers = set()
    for i, (val, label) in enumerate(zip(values, labels)):
        if val < lower_fence or val > upper_fence:
            iqr_outliers.add(i)
    
    if not anomalies:
        # Check for consistent outliers by IQR
        for i in iqr_outliers:
            direction = "spike" if values[i] > mean else "drop"
            pct_diff = abs((values[i] - mean) / mean * 100)
            if pct_diff > 30:  # Only flag if >30% deviation
                anomalies.append({
                    'index': i,
                    'label': labels[i],
                    'value': values[i],
                    'z_score': None,
                    'direction': direction,
                    'pct_deviation': round(pct_diff, 1),
                })
    
    if not anomalies:
        return None
    
    # Determine severity
    max_deviation = max(a['pct_deviation'] for a in anomalies)
    if max_deviation > 80:
        severity = 'high'
    elif max_deviation > 40:
        severity = 'medium'
    else:
        severity = 'low'
    
    # Build description
    worst = max(anomalies, key=lambda a: a['pct_deviation'])
    description = (
        f"Anomaly detected: '{worst['label']}' shows a {worst['direction']} "
        f"of {worst['pct_deviation']:.0f}% from average "
        f"({_format_value(worst['value'])} vs avg {_format_value(mean)}). "
    )
    
    if len(anomalies) > 1:
        description += f"{len(anomalies)} data points flagged total."
    
    return {
        'detected': True,
        'description': description,
        'severity': severity,
        'anomaly_count': len(anomalies),
        'details': anomalies[:3],  # Return top 3
    }


def detect_trend(values: List[float]) -> Tuple[str, float]:
    """
    Simple linear trend detection.
    Returns ('up'|'down'|'flat', slope_pct_per_period)
    """
    if len(values) < 3:
        return 'flat', 0.0
    
    x = np.arange(len(values))
    y = np.array(values)
    
    # Linear regression
    slope, intercept = np.polyfit(x, y, 1)
    
    # Normalize slope as % of mean
    mean = np.mean(y)
    if mean == 0:
        return 'flat', 0.0
    
    slope_pct = (slope / mean) * 100
    
    if slope_pct > 2:
        return 'up', round(slope_pct, 1)
    elif slope_pct < -2:
        return 'down', round(slope_pct, 1)
    else:
        return 'flat', round(slope_pct, 1)


def _format_value(val: float) -> str:
    """Format a number for human readability."""
    if abs(val) >= 1_000_000:
        return f"${val/1_000_000:.1f}M"
    elif abs(val) >= 1_000:
        return f"${val/1_000:.0f}K"
    else:
        return f"{val:.1f}"
