"""
Evaluation API routes for testing and benchmarking assistants.
"""

import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, Field

from core.database import get_db, Evaluation
from core.logging_config import get_logger
from services.evaluation_service import EvaluationService

router = APIRouter()
logger = get_logger(__name__)


class EvaluationRequest(BaseModel):
    """Evaluation request model."""
    assistant_id: str = Field(..., description="Assistant ID to evaluate")
    test_cases: List[Dict[str, Any]] = Field(..., description="Test cases")
    metrics: List[str] = Field(default=["faithfulness", "answer_relevancy", "context_precision"], description="Metrics to evaluate")
    description: Optional[str] = Field(None, description="Evaluation description")


class TestCase(BaseModel):
    """Test case model."""
    question: str = Field(..., description="Test question")
    expected_answer: Optional[str] = Field(None, description="Expected answer")
    context: Optional[str] = Field(None, description="Expected context")
    metadata: Dict[str, Any] = Field(default={}, description="Additional metadata")


class EvaluationResponse(BaseModel):
    """Evaluation response model."""
    id: str = Field(..., description="Evaluation ID")
    assistant_id: str = Field(..., description="Assistant ID")
    status: str = Field(..., description="Evaluation status")
    metrics: Dict[str, float] = Field(..., description="Evaluation metrics")
    results: List[Dict[str, Any]] = Field(..., description="Detailed results")
    description: Optional[str] = Field(None, description="Evaluation description")
    created_at: datetime = Field(..., description="Creation timestamp")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")


class EvaluationSummary(BaseModel):
    """Evaluation summary model."""
    total_evaluations: int = Field(..., description="Total evaluations")
    by_assistant: Dict[str, int] = Field(..., description="Evaluations by assistant")
    average_scores: Dict[str, float] = Field(..., description="Average scores by metric")
    recent_evaluations: List[EvaluationResponse] = Field(..., description="Recent evaluations")


@router.post("/run", response_model=EvaluationResponse)
async def run_evaluation(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Run evaluation on an assistant with test cases.
    """
    try:
        # Create evaluation record
        evaluation_id = str(uuid.uuid4())
        evaluation = Evaluation(
            id=evaluation_id,
            assistant_id=request.assistant_id,
            status="running",
            description=request.description,
            test_cases=request.test_cases,
            metrics_config={"metrics": request.metrics}
        )
        
        db.add(evaluation)
        await db.commit()
        
        logger.info(
            "Starting evaluation",
            evaluation_id=evaluation_id,
            assistant_id=request.assistant_id,
            test_cases=len(request.test_cases)
        )
        
        # Run evaluation
        evaluation_service = EvaluationService()
        
        try:
            results = await evaluation_service.run_evaluation(
                assistant_id=request.assistant_id,
                test_cases=request.test_cases,
                metrics=request.metrics
            )
            
            # Update evaluation with results
            evaluation.status = "completed"
            evaluation.results = results["detailed_results"]
            evaluation.metrics = results["metrics"]
            evaluation.completed_at = datetime.utcnow()
            
            await db.commit()
            
            logger.info(
                "Evaluation completed",
                evaluation_id=evaluation_id,
                metrics=results["metrics"]
            )
            
            return EvaluationResponse(
                id=evaluation.id,
                assistant_id=evaluation.assistant_id,
                status=evaluation.status,
                metrics=evaluation.metrics,
                results=evaluation.results,
                description=evaluation.description,
                created_at=evaluation.created_at,
                completed_at=evaluation.completed_at
            )
            
        except Exception as e:
            # Update status to failed
            evaluation.status = "failed"
            evaluation.metrics = {"error": str(e)}
            await db.commit()
            
            logger.error(
                "Evaluation failed",
                exc_info=e,
                evaluation_id=evaluation_id
            )
            
            raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error running evaluation", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[EvaluationResponse])
async def list_evaluations(
    assistant_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    List evaluations with optional filtering.
    """
    try:
        query = select(Evaluation)
        
        if assistant_id:
            query = query.where(Evaluation.assistant_id == assistant_id)
        
        if status:
            query = query.where(Evaluation.status == status)
        
        query = query.offset(offset).limit(limit).order_by(Evaluation.created_at.desc())
        
        result = await db.execute(query)
        evaluations = result.scalars().all()
        
        return [
            EvaluationResponse(
                id=eval.id,
                assistant_id=eval.assistant_id,
                status=eval.status,
                metrics=eval.metrics,
                results=eval.results,
                description=eval.description,
                created_at=eval.created_at,
                completed_at=eval.completed_at
            )
            for eval in evaluations
        ]
        
    except Exception as e:
        logger.error("Error listing evaluations", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(
    evaluation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific evaluation details.
    """
    try:
        query = select(Evaluation).where(Evaluation.id == evaluation_id)
        result = await db.execute(query)
        evaluation = result.scalar_one_or_none()
        
        if not evaluation:
            raise HTTPException(status_code=404, detail="Evaluation not found")
        
        return EvaluationResponse(
            id=evaluation.id,
            assistant_id=evaluation.assistant_id,
            status=evaluation.status,
            metrics=evaluation.metrics,
            results=evaluation.results,
            description=evaluation.description,
            created_at=evaluation.created_at,
            completed_at=evaluation.completed_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting evaluation", exc_info=e, evaluation_id=evaluation_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary/overview", response_model=EvaluationSummary)
async def get_evaluation_summary(
    db: AsyncSession = Depends(get_db)
):
    """
    Get evaluation summary and statistics.
    """
    try:
        # Total evaluations
        total_query = select(func.count(Evaluation.id))
        total_result = await db.execute(total_query)
        total_evaluations = total_result.scalar()
        
        # Evaluations by assistant
        assistant_query = select(Evaluation.assistant_id, func.count(Evaluation.id)).group_by(Evaluation.assistant_id)
        assistant_result = await db.execute(assistant_query)
        by_assistant = {row[0]: row[1] for row in assistant_result.fetchall()}
        
        # Recent evaluations
        recent_query = select(Evaluation).where(Evaluation.status == "completed").order_by(Evaluation.completed_at.desc()).limit(10)
        recent_result = await db.execute(recent_query)
        recent_evaluations = recent_result.scalars().all()
        
        # Calculate average scores
        average_scores = {}
        if recent_evaluations:
            metrics_list = []
            for eval in recent_evaluations:
                if eval.metrics:
                    metrics_list.append(eval.metrics)
            
            if metrics_list:
                # Calculate averages for each metric
                all_metrics = set()
                for metrics in metrics_list:
                    all_metrics.update(metrics.keys())
                
                for metric in all_metrics:
                    if metric != "error":  # Skip error entries
                        values = [m.get(metric, 0) for m in metrics_list if metric in m and isinstance(m[metric], (int, float))]
                        if values:
                            average_scores[metric] = sum(values) / len(values)
        
        return EvaluationSummary(
            total_evaluations=total_evaluations,
            by_assistant=by_assistant,
            average_scores=average_scores,
            recent_evaluations=[
                EvaluationResponse(
                    id=eval.id,
                    assistant_id=eval.assistant_id,
                    status=eval.status,
                    metrics=eval.metrics,
                    results=eval.results,
                    description=eval.description,
                    created_at=eval.created_at,
                    completed_at=eval.completed_at
                )
                for eval in recent_evaluations
            ]
        )
        
    except Exception as e:
        logger.error("Error getting evaluation summary", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/benchmark/{assistant_id}")
async def run_benchmark(
    assistant_id: str,
    benchmark_name: str = "default",
    db: AsyncSession = Depends(get_db)
):
    """
    Run predefined benchmark tests on an assistant.
    """
    try:
        evaluation_service = EvaluationService()
        
        # Get benchmark test cases
        test_cases = await evaluation_service.get_benchmark_cases(assistant_id, benchmark_name)
        
        if not test_cases:
            raise HTTPException(status_code=404, detail=f"Benchmark '{benchmark_name}' not found for assistant")
        
        # Create evaluation record
        evaluation_id = str(uuid.uuid4())
        evaluation = Evaluation(
            id=evaluation_id,
            assistant_id=assistant_id,
            status="running",
            description=f"Benchmark: {benchmark_name}",
            test_cases=test_cases,
            metrics_config={"metrics": ["faithfulness", "answer_relevancy", "context_precision", "hallucination_rate"]}
        )
        
        db.add(evaluation)
        await db.commit()
        
        # Run evaluation
        try:
            results = await evaluation_service.run_evaluation(
                assistant_id=assistant_id,
                test_cases=test_cases,
                metrics=["faithfulness", "answer_relevancy", "context_precision", "hallucination_rate"]
            )
            
            # Update evaluation with results
            evaluation.status = "completed"
            evaluation.results = results["detailed_results"]
            evaluation.metrics = results["metrics"]
            evaluation.completed_at = datetime.utcnow()
            
            await db.commit()
            
            logger.info(
                "Benchmark completed",
                evaluation_id=evaluation_id,
                assistant_id=assistant_id,
                benchmark=benchmark_name,
                metrics=results["metrics"]
            )
            
            return {
                "evaluation_id": evaluation_id,
                "message": f"Benchmark '{benchmark_name}' completed successfully",
                "metrics": results["metrics"]
            }
            
        except Exception as e:
            evaluation.status = "failed"
            evaluation.metrics = {"error": str(e)}
            await db.commit()
            
            logger.error(
                "Benchmark failed",
                exc_info=e,
                evaluation_id=evaluation_id,
                assistant_id=assistant_id,
                benchmark=benchmark_name
            )
            
            raise HTTPException(status_code=500, detail=f"Benchmark failed: {str(e)}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error running benchmark", exc_info=e, assistant_id=assistant_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/benchmarks/available")
async def list_available_benchmarks():
    """
    List available benchmark tests.
    """
    try:
        benchmarks = {
            "legal": [
                {
                    "name": "contract_analysis",
                    "description": "Contract analysis benchmark with 50 test cases",
                    "test_count": 50
                },
                {
                    "name": "legal_reasoning", 
                    "description": "Legal reasoning and interpretation benchmark",
                    "test_count": 30
                }
            ],
            "medical": [
                {
                    "name": "literature_search",
                    "description": "Medical literature search and summarization benchmark",
                    "test_count": 40
                },
                {
                    "name": "drug_interactions",
                    "description": "Drug interaction detection benchmark",
                    "test_count": 25
                }
            ],
            "financial": [
                {
                    "name": "financial_analysis",
                    "description": "Financial statement analysis benchmark",
                    "test_count": 35
                },
                {
                    "name": "market_research",
                    "description": "Market research and company analysis benchmark", 
                    "test_count": 30
                }
            ]
        }
        
        return benchmarks
        
    except Exception as e:
        logger.error("Error listing benchmarks", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))