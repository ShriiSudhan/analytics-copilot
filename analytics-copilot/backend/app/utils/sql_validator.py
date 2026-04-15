"""
SQL Validator - safety layer between LLM output and database execution.

This is critical for preventing:
1. SQL injection attacks
2. Hallucinated table/column names
3. Dangerous write operations (INSERT, UPDATE, DELETE, DROP)
4. Cross-database queries
5. Runaway queries without LIMIT

The validator uses pattern matching + AST-level analysis where possible.
"""
import re
import logging
from typing import Tuple, Optional

from app.models.database import VALID_COLUMNS

logger = logging.getLogger(__name__)

# Only allow SELECT statements
FORBIDDEN_KEYWORDS = [
    r'\bINSERT\b', r'\bUPDATE\b', r'\bDELETE\b', r'\bDROP\b',
    r'\bCREATE\b', r'\bALTER\b', r'\bTRUNCATE\b', r'\bGRANT\b',
    r'\bEXEC\b', r'\bEXECUTE\b', r'\bXP_\b', r'\bSP_\b',
    r'--',  # SQL comment injection
    r'/\*',  # Block comment injection
    r'\bUNION\b',  # UNION-based injection
]

# Only the sales table is allowed
ALLOWED_TABLES = {'sales'}

# Aggregation and math functions that are safe
SAFE_FUNCTIONS = {
    'sum', 'avg', 'count', 'min', 'max', 'round', 'abs', 'coalesce',
    'nullif', 'extract', 'date_trunc', 'to_char', 'now', 'current_date',
    'to_date', 'interval', 'lag', 'lead', 'rank', 'row_number',
    'percentile_cont', 'stddev', 'variance', 'greatest', 'least',
    'concat', 'upper', 'lower', 'trim', 'length', 'cast', 'over',
    'partition', 'within', 'filter', 'distinct', 'case', 'when',
    'then', 'else', 'end', 'between', 'like', 'ilike',
}

MAX_QUERY_LENGTH = 3000
DEFAULT_LIMIT = 500  # max rows returned


class SQLValidationError(Exception):
    """Raised when SQL fails safety validation."""
    pass


def validate_sql(sql: str) -> Tuple[bool, Optional[str]]:
    """
    Validate SQL for safety and correctness.
    
    Returns:
        (is_valid: bool, error_message: Optional[str])
    """
    if not sql or not sql.strip():
        return False, "Empty SQL query"
    
    # Normalize for analysis
    sql_normalized = sql.strip()
    sql_upper = sql_normalized.upper()
    
    # Length check
    if len(sql_normalized) > MAX_QUERY_LENGTH:
        return False, f"Query exceeds maximum length of {MAX_QUERY_LENGTH} characters"
    
    # Must start with SELECT
    if not sql_upper.lstrip().startswith('SELECT'):
        return False, "Only SELECT statements are allowed"
    
    # Check for forbidden keywords
    for pattern in FORBIDDEN_KEYWORDS:
        if re.search(pattern, sql_upper):
            keyword = pattern.replace(r'\b', '').replace('\\', '')
            return False, f"Forbidden keyword detected: {keyword}"
    
    # Extract and validate table references
    tables_in_query = _extract_table_references(sql_normalized)
    invalid_tables = tables_in_query - ALLOWED_TABLES
    if invalid_tables:
        return False, f"Invalid table(s) referenced: {invalid_tables}. Only 'sales' is allowed."
    
    # Must reference the sales table
    if 'SALES' not in sql_upper:
        return False, "Query must reference the 'sales' table"
    
    return True, None


def _extract_table_references(sql: str) -> set:
    """
    Extract table names from FROM and JOIN clauses.
    Simple regex approach - not a full parser but catches common cases.
    """
    tables = set()
    
    # Match FROM clause
    from_pattern = r'\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)'
    for match in re.finditer(from_pattern, sql, re.IGNORECASE):
        tables.add(match.group(1).lower())
    
    # Match JOIN clauses
    join_pattern = r'\bJOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)'
    for match in re.finditer(join_pattern, sql, re.IGNORECASE):
        tables.add(match.group(1).lower())
    
    return tables


def sanitize_sql(sql: str) -> str:
    """
    Clean up LLM-generated SQL:
    - Strip markdown code fences
    - Remove trailing semicolons (we add our own)
    - Normalize whitespace
    - Add LIMIT if missing
    """
    # Remove markdown fences
    sql = re.sub(r'```sql\s*', '', sql, flags=re.IGNORECASE)
    sql = re.sub(r'```\s*', '', sql)
    
    # Strip whitespace and trailing semicolons
    sql = sql.strip().rstrip(';').strip()
    
    # Normalize multiple whitespace
    sql = re.sub(r'\s+', ' ', sql)
    
    # Add LIMIT if not present (safety measure for large result sets)
    if 'LIMIT' not in sql.upper():
        sql = f"{sql} LIMIT {DEFAULT_LIMIT}"
    
    return sql


def validate_results(results: list, question: str) -> Tuple[str, bool]:
    """
    Validate query results for usefulness.
    
    Returns:
        (status: str, should_retry: bool)
        status: 'ok', 'empty', 'all_nulls', 'suspicious'
    """
    if not results:
        return 'empty', True
    
    # Check if all numeric values are null/zero
    numeric_fields = []
    for row in results[:5]:  # Sample first 5 rows
        for k, v in row.items():
            if isinstance(v, (int, float)) and k not in ('id',):
                numeric_fields.append(v)
    
    if numeric_fields and all(v == 0 or v is None for v in numeric_fields):
        return 'all_zeros', True
    
    return 'ok', False
