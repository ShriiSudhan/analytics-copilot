"""
Analytics Orchestrator - chains all 5 agent steps into a coherent pipeline.

This is the main entry point for the analytics workflow.

Pipeline:
1. Intent Understanding → what does the user want?
2. SQL Generation → how do we query for it?
3. Data Retrieval → execute and validate
4. Insight Generation → what does the data mean?
5. Recommendation → what should we do about it?

Plus cross-cutting concerns:
- Memory (session history)
- Anomaly detection
- Reasoning step tracking
- Error handling with graceful degradation
"""
import logging
import time
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime

from sqlalchemy.orm import Session

from app.agents.step1_intent import understand_intent
from app.agents.step2_sql_gen import generate_sql
from app.agents.step3_data_retrieval import execute_with_fallback, get_context_stats, format_results_for_display
from app.agents.step4_insight import generate_insights
from app.agents.step5_recommendation import build_recommendation
from app.utils.anomaly_detector import detect_anomalies
from app.models.schemas import (
    AnalyticsResponse, SupportingMetric, ReasoningStep, AnomalyInfo
)
from app.models.database import QueryMemory

logger = logging.getLogger(__name__)


class AnalyticsOrchestrator:
    """
    Coordinates the multi-step agentic analytics pipeline.
    
    Each step is tracked independently so we can:
    - Report partial results if a step fails
    - Show reasoning transparency to the user
    - Retry specific steps without rerunning everything
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.reasoning_steps: List[ReasoningStep] = []
        self.step_count = 0
    
    def _record_step(self, name: str, description: str, status: str = "success"):
        """Track each pipeline step for transparency."""
        self.step_count += 1
        self.reasoning_steps.append(ReasoningStep(
            step=self.step_count,
            name=name,
            description=description,
            status=status,
        ))
    
    async def run(
        self,
        question: str,
        session_id: str,
        show_reasoning: bool = False,
    ) -> AnalyticsResponse:
        """
        Execute the full analytics pipeline.
        
        Args:
            question: User's natural language question
            session_id: Session ID for memory
            show_reasoning: Whether to include step-by-step reasoning
        
        Returns:
            Complete AnalyticsResponse with insights + recommendations
        """
        pipeline_start = time.time()
        logger.info(f"[Pipeline] Starting for session={session_id}: '{question}'")
        
        try:
            # ── STEP 1: INTENT UNDERSTANDING ────────────────────────────────
            memory_context = self._get_memory_context(session_id)
            
            try:
                intent = understand_intent(question, memory_context)
                self._record_step(
                    "Intent Understanding",
                    f"Classified as '{intent['intent']}' | scope: {intent['time_scope']} | type: {intent['question_type']}",
                    "success"
                )
            except Exception as e:
                logger.error(f"[Pipeline] Step 1 failed: {e}")
                self._record_step("Intent Understanding", f"Failed: {e}", "error")
                # Use default intent
                intent = {
                    'intent': 'general_analysis',
                    'time_scope': 'all_time',
                    'dimensions': ['region'],
                    'metrics': ['revenue'],
                    'filters': {},
                    'question_type': 'summary',
                    'limit_n': None,
                    'complexity': 'medium',
                }
            
            # ── STEP 2: SQL GENERATION ───────────────────────────────────────
            try:
                sql, attempt_count = generate_sql(question, intent)
                sql_status = "success" if attempt_count > 0 else "fallback"
                attempt_desc = "first attempt" if attempt_count == 1 else (
                    "retry" if attempt_count == 2 else "fallback query"
                )
                self._record_step(
                    "SQL Generation",
                    f"Generated SQL ({attempt_desc})",
                    sql_status
                )
            except Exception as e:
                logger.error(f"[Pipeline] Step 2 failed: {e}")
                self._record_step("SQL Generation", f"Failed: {e}", "error")
                return self._error_response(question, session_id, str(e))
            
            # ── STEP 3: DATA RETRIEVAL ───────────────────────────────────────
            try:
                context_stats = get_context_stats(self.db)
                results, exec_time_ms, data_status, sql_used = execute_with_fallback(
                    self.db, sql
                )
                
                retrieval_desc = (
                    f"Retrieved {len(results)} rows in {exec_time_ms:.0f}ms"
                    + (f" [status: {data_status}]" if data_status != 'ok' else "")
                )
                self._record_step("Data Retrieval", retrieval_desc, "success" if results else "warning")
                
            except Exception as e:
                logger.error(f"[Pipeline] Step 3 failed: {e}")
                self._record_step("Data Retrieval", f"Query execution failed: {e}", "error")
                return self._error_response(question, session_id, str(e), sql)
            
            # ── ANOMALY DETECTION ────────────────────────────────────────────
            anomaly_info = None
            try:
                anomaly_raw = detect_anomalies(results)
                if anomaly_raw and anomaly_raw.get('detected'):
                    anomaly_info = AnomalyInfo(
                        detected=True,
                        description=anomaly_raw.get('description'),
                        severity=anomaly_raw.get('severity'),
                    )
                    self._record_step(
                        "Anomaly Detection",
                        f"⚠️ Anomaly detected ({anomaly_raw.get('severity')} severity): {anomaly_raw.get('description', '')[:100]}",
                        "warning"
                    )
                else:
                    self._record_step("Anomaly Detection", "No anomalies detected", "success")
            except Exception as e:
                logger.warning(f"[Pipeline] Anomaly detection failed: {e}")
                self._record_step("Anomaly Detection", f"Detection skipped: {e}", "warning")
            
            # ── STEP 4: INSIGHT GENERATION ───────────────────────────────────
            try:
                insight_data = generate_insights(question, intent, results, context_stats)
                self._record_step(
                    "Insight Generation",
                    f"Generated insight: \"{insight_data.get('insight', '')[:80]}...\"",
                    "success"
                )
            except Exception as e:
                logger.error(f"[Pipeline] Step 4 failed: {e}")
                self._record_step("Insight Generation", f"Failed: {e}", "error")
                insight_data = {
                    'insight': f"Query returned {len(results)} records. Review the data table for details.",
                    'possible_reason': "Automated analysis unavailable.",
                    'suggested_action': "Review the data manually.",
                    'key_metrics': []
                }
            
            # ── STEP 5: RECOMMENDATION ───────────────────────────────────────
            try:
                recommendation = build_recommendation(
                    question, intent, insight_data,
                    anomaly_raw if 'anomaly_raw' in dir() else None,
                    results
                )
                self._record_step(
                    "Recommendation",
                    f"Generated: \"{recommendation[:80]}...\"",
                    "success"
                )
            except Exception as e:
                logger.warning(f"[Pipeline] Step 5 failed: {e}")
                self._record_step("Recommendation", f"Used default recommendation", "warning")
                recommendation = insight_data.get('suggested_action', 'Review results with your team.')
            
            # ── BUILD RESPONSE ───────────────────────────────────────────────
            pipeline_time_ms = (time.time() - pipeline_start) * 1000
            
            # Extract supporting metrics from insight
            supporting_metrics = self._build_supporting_metrics(
                insight_data.get('key_metrics', []), results, intent
            )
            
            # Save to memory
            self._save_to_memory(session_id, question, sql_used, intent, insight_data.get('insight', ''))
            
            # Get related past queries for context
            related_queries = self._get_related_queries(session_id, question)
            
            response = AnalyticsResponse(
                intent=intent.get('intent', 'analysis').replace('_', ' ').title(),
                insight=insight_data.get('insight', ''),
                supporting_metrics=supporting_metrics,
                data_table=format_results_for_display(results, max_rows=50),
                possible_reason=insight_data.get('possible_reason', ''),
                suggested_action=recommendation,
                generated_sql=sql_used,
                reasoning_steps=self.reasoning_steps if show_reasoning else None,
                anomaly=anomaly_info,
                rows_analyzed=len(results),
                query_time_ms=round(pipeline_time_ms, 1),
                session_id=session_id,
                related_past_queries=related_queries if related_queries else None,
            )
            
            logger.info(f"[Pipeline] Complete in {pipeline_time_ms:.0f}ms | {len(results)} rows")
            return response
            
        except Exception as e:
            logger.exception(f"[Pipeline] Unexpected error: {e}")
            return self._error_response(question, session_id, str(e))
    
    def _build_supporting_metrics(
        self,
        llm_metrics: List[Dict],
        results: List[Dict],
        intent: Dict,
    ) -> List[SupportingMetric]:
        """Convert LLM-generated metrics to typed SupportingMetric objects."""
        metrics = []
        
        for m in llm_metrics[:5]:  # Max 5 metrics
            try:
                metrics.append(SupportingMetric(
                    label=str(m.get('label', 'Metric')),
                    value=m.get('value'),
                    unit=m.get('unit'),
                    change_pct=m.get('change_pct'),
                ))
            except Exception:
                continue
        
        # Always add row count as context
        if results is not None:
            metrics.append(SupportingMetric(
                label="Records Analyzed",
                value=len(results),
                unit="count",
            ))
        
        return metrics
    
    def _get_memory_context(self, session_id: str) -> str:
        """Retrieve recent query history for this session."""
        try:
            recent = (
                self.db.query(QueryMemory)
                .filter(QueryMemory.session_id == session_id)
                .order_by(QueryMemory.created_at.desc())
                .limit(3)
                .all()
            )
            if not recent:
                return ""
            
            summaries = [f"Q: {m.user_question} → {m.intent}" for m in recent]
            return " | ".join(summaries)
        except Exception:
            return ""
    
    def _get_related_queries(self, session_id: str, current_question: str) -> List[str]:
        """Get past questions from this session for reference."""
        try:
            past = (
                self.db.query(QueryMemory)
                .filter(QueryMemory.session_id == session_id)
                .order_by(QueryMemory.created_at.desc())
                .limit(5)
                .all()
            )
            return [m.user_question for m in past if m.user_question != current_question][:3]
        except Exception:
            return []
    
    def _save_to_memory(
        self, session_id: str, question: str, sql: str,
        intent: Dict, insight: str
    ):
        """Persist query to memory for future context."""
        try:
            memory = QueryMemory(
                session_id=session_id,
                user_question=question,
                generated_sql=sql,
                intent=intent.get('intent', 'unknown'),
                insight_summary=insight[:500] if insight else None,
            )
            self.db.add(memory)
            self.db.commit()
        except Exception as e:
            logger.warning(f"[Memory] Failed to save: {e}")
            self.db.rollback()
    
    def _error_response(
        self, question: str, session_id: str,
        error: str, sql: Optional[str] = None
    ) -> AnalyticsResponse:
        """Build a graceful error response."""
        return AnalyticsResponse(
            intent="Error",
            insight=f"Unable to complete analysis: {error}",
            supporting_metrics=[],
            data_table=None,
            possible_reason="A technical error occurred during analysis.",
            suggested_action="Please rephrase your question or try a simpler query.",
            generated_sql=sql,
            reasoning_steps=self.reasoning_steps,
            rows_analyzed=0,
            session_id=session_id,
        )
