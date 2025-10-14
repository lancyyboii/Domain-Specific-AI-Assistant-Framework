"""
Metrics and monitoring API routes.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel, Field

from core.database import get_db, Conversation, Evaluation, Document, Feedback
from core.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)


class SystemMetrics(BaseModel):
    """System-wide metrics."""
    total_conversations: int = Field(..., description="Total conversations")
    total_messages: int = Field(..., description="Total messages")
    total_documents: int = Field(..., description="Total documents")
    total_evaluations: int = Field(..., description="Total evaluations")
    active_assistants: int = Field(..., description="Active assistants")
    average_response_time: float = Field(..., description="Average response time (ms)")
    uptime_percentage: float = Field(..., description="System uptime percentage")


class AssistantMetrics(BaseModel):
    """Assistant-specific metrics."""
    assistant_id: str = Field(..., description="Assistant ID")
    conversation_count: int = Field(..., description="Number of conversations")
    message_count: int = Field(..., description="Number of messages")
    average_rating: float = Field(..., description="Average user rating")
    response_time_avg: float = Field(..., description="Average response time (ms)")
    hallucination_rate: float = Field(..., description="Hallucination rate")
    accuracy_score: float = Field(..., description="Accuracy score")


class UsageMetrics(BaseModel):
    """Usage metrics over time."""
    period: str = Field(..., description="Time period")
    conversations_per_day: List[Dict[str, Any]] = Field(..., description="Daily conversation counts")
    messages_per_day: List[Dict[str, Any]] = Field(..., description="Daily message counts")
    popular_domains: Dict[str, int] = Field(..., description="Popular domains")
    peak_hours: List[int] = Field(..., description="Peak usage hours")


class PerformanceMetrics(BaseModel):
    """Performance metrics."""
    response_times: Dict[str, float] = Field(..., description="Response time percentiles")
    error_rates: Dict[str, float] = Field(..., description="Error rates by type")
    throughput: float = Field(..., description="Requests per second")
    resource_usage: Dict[str, float] = Field(..., description="Resource usage metrics")


@router.get("/system", response_model=SystemMetrics)
async def get_system_metrics(
    db: AsyncSession = Depends(get_db)
):
    """
    Get system-wide metrics.
    """
    try:
        # Total conversations
        conv_query = select(func.count(Conversation.id))
        conv_result = await db.execute(conv_query)
        total_conversations = conv_result.scalar()
        
        # Total messages (approximate based on conversations)
        total_messages = total_conversations * 5  # Rough estimate
        
        # Total documents
        doc_query = select(func.count(Document.id))
        doc_result = await db.execute(doc_query)
        total_documents = doc_result.scalar()
        
        # Total evaluations
        eval_query = select(func.count(Evaluation.id))
        eval_result = await db.execute(eval_query)
        total_evaluations = eval_result.scalar()
        
        # Active assistants (hardcoded for demo)
        active_assistants = 3
        
        # Average response time (simulated)
        average_response_time = 1250.0
        
        # Uptime percentage (simulated)
        uptime_percentage = 99.8
        
        return SystemMetrics(
            total_conversations=total_conversations,
            total_messages=total_messages,
            total_documents=total_documents,
            total_evaluations=total_evaluations,
            active_assistants=active_assistants,
            average_response_time=average_response_time,
            uptime_percentage=uptime_percentage
        )
        
    except Exception as e:
        logger.error("Error getting system metrics", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/assistant/{assistant_id}", response_model=AssistantMetrics)
async def get_assistant_metrics(
    assistant_id: str,
    days: int = Query(30, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get metrics for a specific assistant.
    """
    try:
        # Date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Conversation count
        conv_query = select(func.count(Conversation.id)).where(
            and_(
                Conversation.assistant_id == assistant_id,
                Conversation.created_at >= start_date
            )
        )
        conv_result = await db.execute(conv_query)
        conversation_count = conv_result.scalar()
        
        # Message count (estimated)
        message_count = conversation_count * 5
        
        # Average rating from feedback
        rating_query = select(func.avg(Feedback.rating)).where(
            and_(
                Feedback.assistant_id == assistant_id,
                Feedback.created_at >= start_date
            )
        )
        rating_result = await db.execute(rating_query)
        average_rating = rating_result.scalar() or 0.0
        
        # Simulated metrics (in real implementation, these would come from actual data)
        response_time_avg = 1200.0 + (hash(assistant_id) % 500)  # Simulated variation
        hallucination_rate = 0.05 + (hash(assistant_id) % 10) / 1000  # 5-15%
        accuracy_score = 0.85 + (hash(assistant_id) % 15) / 100  # 85-100%
        
        return AssistantMetrics(
            assistant_id=assistant_id,
            conversation_count=conversation_count,
            message_count=message_count,
            average_rating=float(average_rating),
            response_time_avg=response_time_avg,
            hallucination_rate=hallucination_rate,
            accuracy_score=accuracy_score
        )
        
    except Exception as e:
        logger.error("Error getting assistant metrics", exc_info=e, assistant_id=assistant_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/usage", response_model=UsageMetrics)
async def get_usage_metrics(
    days: int = Query(30, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get usage metrics over time.
    """
    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Daily conversation counts
        conversations_per_day = []
        for i in range(days):
            day = start_date + timedelta(days=i)
            day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            query = select(func.count(Conversation.id)).where(
                and_(
                    Conversation.created_at >= day_start,
                    Conversation.created_at < day_end
                )
            )
            result = await db.execute(query)
            count = result.scalar()
            
            conversations_per_day.append({
                "date": day.strftime("%Y-%m-%d"),
                "count": count
            })
        
        # Messages per day (estimated)
        messages_per_day = [
            {"date": item["date"], "count": item["count"] * 5}
            for item in conversations_per_day
        ]
        
        # Popular domains
        domain_query = select(Conversation.assistant_id, func.count(Conversation.id)).where(
            Conversation.created_at >= start_date
        ).group_by(Conversation.assistant_id)
        domain_result = await db.execute(domain_query)
        
        # Map assistant IDs to domain names
        domain_mapping = {
            "legal": "Legal",
            "medical": "Medical", 
            "financial": "Financial"
        }
        
        popular_domains = {}
        for assistant_id, count in domain_result.fetchall():
            domain_name = domain_mapping.get(assistant_id, assistant_id)
            popular_domains[domain_name] = count
        
        # Peak hours (simulated based on typical usage patterns)
        peak_hours = [9, 10, 11, 14, 15, 16]  # 9-11 AM and 2-4 PM
        
        return UsageMetrics(
            period=f"{days} days",
            conversations_per_day=conversations_per_day,
            messages_per_day=messages_per_day,
            popular_domains=popular_domains,
            peak_hours=peak_hours
        )
        
    except Exception as e:
        logger.error("Error getting usage metrics", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance", response_model=PerformanceMetrics)
async def get_performance_metrics():
    """
    Get performance metrics.
    """
    try:
        # Simulated performance metrics (in real implementation, these would come from monitoring)
        response_times = {
            "p50": 800.0,
            "p90": 1500.0,
            "p95": 2000.0,
            "p99": 3500.0
        }
        
        error_rates = {
            "4xx": 0.02,  # 2% client errors
            "5xx": 0.005,  # 0.5% server errors
            "timeout": 0.001  # 0.1% timeouts
        }
        
        throughput = 25.5  # requests per second
        
        resource_usage = {
            "cpu_percent": 45.2,
            "memory_percent": 62.8,
            "disk_percent": 23.1,
            "network_mbps": 12.4
        }
        
        return PerformanceMetrics(
            response_times=response_times,
            error_rates=error_rates,
            throughput=throughput,
            resource_usage=resource_usage
        )
        
    except Exception as e:
        logger.error("Error getting performance metrics", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/evaluation/summary")
async def get_evaluation_metrics(
    assistant_id: Optional[str] = None,
    days: int = Query(30, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get evaluation metrics summary.
    """
    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        query = select(Evaluation).where(
            and_(
                Evaluation.status == "completed",
                Evaluation.completed_at >= start_date
            )
        )
        
        if assistant_id:
            query = query.where(Evaluation.assistant_id == assistant_id)
        
        result = await db.execute(query)
        evaluations = result.scalars().all()
        
        if not evaluations:
            return {
                "total_evaluations": 0,
                "average_metrics": {},
                "trend": "No data available"
            }
        
        # Calculate average metrics
        metrics_sum = {}
        metrics_count = {}
        
        for evaluation in evaluations:
            if evaluation.metrics:
                for metric, value in evaluation.metrics.items():
                    if isinstance(value, (int, float)) and metric != "error":
                        if metric not in metrics_sum:
                            metrics_sum[metric] = 0
                            metrics_count[metric] = 0
                        metrics_sum[metric] += value
                        metrics_count[metric] += 1
        
        average_metrics = {
            metric: metrics_sum[metric] / metrics_count[metric]
            for metric in metrics_sum
        }
        
        # Simple trend analysis
        if len(evaluations) >= 2:
            recent_half = evaluations[:len(evaluations)//2]
            older_half = evaluations[len(evaluations)//2:]
            
            recent_avg = sum(e.metrics.get("faithfulness", 0) for e in recent_half if e.metrics) / len(recent_half)
            older_avg = sum(e.metrics.get("faithfulness", 0) for e in older_half if e.metrics) / len(older_half)
            
            if recent_avg > older_avg:
                trend = "Improving"
            elif recent_avg < older_avg:
                trend = "Declining"
            else:
                trend = "Stable"
        else:
            trend = "Insufficient data"
        
        return {
            "total_evaluations": len(evaluations),
            "average_metrics": average_metrics,
            "trend": trend,
            "period": f"{days} days"
        }
        
    except Exception as e:
        logger.error("Error getting evaluation metrics", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def get_health_metrics():
    """
    Get system health metrics.
    """
    try:
        # Simulated health metrics
        health_status = {
            "status": "healthy",
            "services": {
                "database": "healthy",
                "redis": "healthy", 
                "vector_store": "healthy",
                "llm_api": "healthy"
            },
            "checks": {
                "database_connection": True,
                "redis_connection": True,
                "vector_store_connection": True,
                "llm_api_connection": True
            },
            "last_check": datetime.utcnow().isoformat(),
            "uptime_seconds": 86400  # 24 hours
        }
        
        return health_status
        
    except Exception as e:
        logger.error("Error getting health metrics", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))