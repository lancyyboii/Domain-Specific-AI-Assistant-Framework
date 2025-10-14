"""
Comprehensive evaluation service for AI Assistant Framework.
Implements RAGAS metrics, LLM-as-judge, benchmark datasets, and A/B testing.
"""

import json
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import statistics
from collections import defaultdict
import uuid

from core.config import get_settings
from core.logging_config import get_logger
from core.base_classes import BaseEvaluator, EvaluationMetric
from services.llm_service import LLMService
from services.hallucination_detector import HallucinationDetector

settings = get_settings()
logger = get_logger(__name__)


class EvaluationService(BaseEvaluator):
    """
    Comprehensive evaluation service implementing multiple evaluation frameworks.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.llm_service = LLMService()
        self.hallucination_detector = HallucinationDetector(config.get("hallucination", {}))
        
        # Evaluation metrics configuration
        self.metrics_config = {
            "faithfulness": {"weight": 0.25, "threshold": 0.7},
            "answer_relevancy": {"weight": 0.20, "threshold": 0.7},
            "context_precision": {"weight": 0.15, "threshold": 0.7},
            "context_recall": {"weight": 0.15, "threshold": 0.7},
            "hallucination_rate": {"weight": 0.15, "threshold": 0.3},
            "response_time": {"weight": 0.10, "threshold": 3.0}
        }
        
        # Update from config
        self.metrics_config.update(config.get("metrics", {}))
        
        # Benchmark datasets
        self.benchmark_datasets = {
            "legal": self._load_legal_benchmarks(),
            "medical": self._load_medical_benchmarks(),
            "financial": self._load_financial_benchmarks()
        }
    
    async def evaluate_response(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]],
        ground_truth: Optional[str] = None,
        assistant_type: str = "general"
    ) -> Dict[str, Any]:
        """
        Comprehensive response evaluation using multiple metrics.
        """
        try:
            start_time = datetime.utcnow()
            evaluation_id = str(uuid.uuid4())
            
            logger.info(
                "Starting response evaluation",
                evaluation_id=evaluation_id,
                assistant_type=assistant_type
            )
            
            # Initialize evaluation results
            evaluation_results = {
                "evaluation_id": evaluation_id,
                "timestamp": start_time.isoformat(),
                "assistant_type": assistant_type,
                "query": query,
                "response": response,
                "metrics": {},
                "overall_score": 0.0,
                "grade": "F",
                "recommendations": [],
                "processing_time": 0.0
            }
            
            # Run all evaluation metrics in parallel
            evaluation_tasks = [
                self._evaluate_faithfulness(query, response, context),
                self._evaluate_answer_relevancy(query, response),
                self._evaluate_context_precision(query, context),
                self._evaluate_context_recall(query, response, context),
                self._evaluate_hallucination_rate(query, response, context),
                self._evaluate_response_quality(query, response, ground_truth)
            ]
            
            if ground_truth:
                evaluation_tasks.append(
                    self._evaluate_semantic_similarity(response, ground_truth)
                )
            
            # Execute evaluations
            results = await asyncio.gather(*evaluation_tasks, return_exceptions=True)
            
            # Process results
            metric_names = [
                "faithfulness", "answer_relevancy", "context_precision",
                "context_recall", "hallucination_rate", "response_quality"
            ]
            
            if ground_truth:
                metric_names.append("semantic_similarity")
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Error in {metric_names[i]} evaluation", exc_info=result)
                    evaluation_results["metrics"][metric_names[i]] = {
                        "score": 0.0,
                        "error": str(result)
                    }
                else:
                    evaluation_results["metrics"][metric_names[i]] = result
            
            # Calculate overall score
            overall_score = await self._calculate_overall_score(evaluation_results["metrics"])
            evaluation_results["overall_score"] = overall_score
            evaluation_results["grade"] = self._get_grade(overall_score)
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(evaluation_results["metrics"])
            evaluation_results["recommendations"] = recommendations
            
            # Calculate processing time
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            evaluation_results["processing_time"] = processing_time
            
            logger.info(
                "Response evaluation completed",
                evaluation_id=evaluation_id,
                overall_score=overall_score,
                grade=evaluation_results["grade"],
                processing_time=processing_time
            )
            
            return evaluation_results
            
        except Exception as e:
            logger.error("Error in response evaluation", exc_info=e)
            return {
                "evaluation_id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e),
                "overall_score": 0.0,
                "grade": "F"
            }
    
    async def run_benchmark_evaluation(
        self,
        assistant_type: str,
        assistant_function: callable,
        benchmark_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run benchmark evaluation on predefined test cases.
        """
        try:
            logger.info(
                "Starting benchmark evaluation",
                assistant_type=assistant_type,
                benchmark_name=benchmark_name
            )
            
            # Get benchmark dataset
            if benchmark_name and benchmark_name in self.benchmark_datasets.get(assistant_type, {}):
                test_cases = self.benchmark_datasets[assistant_type][benchmark_name]
            else:
                test_cases = self._get_default_benchmark(assistant_type)
            
            if not test_cases:
                raise ValueError(f"No benchmark data available for {assistant_type}")
            
            # Run evaluation on all test cases
            results = []
            for i, test_case in enumerate(test_cases):
                try:
                    # Get assistant response
                    response = await assistant_function(
                        test_case["query"],
                        test_case.get("context", [])
                    )
                    
                    # Evaluate response
                    evaluation = await self.evaluate_response(
                        test_case["query"],
                        response["response"],
                        response.get("context", []),
                        test_case.get("expected_answer"),
                        assistant_type
                    )
                    
                    results.append({
                        "test_case_id": test_case.get("id", f"test_{i}"),
                        "query": test_case["query"],
                        "response": response["response"],
                        "evaluation": evaluation,
                        "passed": evaluation["overall_score"] >= 0.7
                    })
                    
                except Exception as e:
                    logger.error(f"Error evaluating test case {i}", exc_info=e)
                    results.append({
                        "test_case_id": test_case.get("id", f"test_{i}"),
                        "query": test_case["query"],
                        "error": str(e),
                        "passed": False
                    })
            
            # Calculate benchmark statistics
            benchmark_stats = await self._calculate_benchmark_statistics(results)
            
            return {
                "benchmark_name": benchmark_name or f"{assistant_type}_default",
                "assistant_type": assistant_type,
                "timestamp": datetime.utcnow().isoformat(),
                "total_test_cases": len(test_cases),
                "results": results,
                "statistics": benchmark_stats
            }
            
        except Exception as e:
            logger.error("Error in benchmark evaluation", exc_info=e)
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def run_ab_test(
        self,
        test_name: str,
        variant_a_function: callable,
        variant_b_function: callable,
        test_cases: List[Dict[str, Any]],
        assistant_type: str = "general"
    ) -> Dict[str, Any]:
        """
        Run A/B testing between two assistant variants.
        """
        try:
            logger.info(
                "Starting A/B test",
                test_name=test_name,
                assistant_type=assistant_type,
                test_cases_count=len(test_cases)
            )
            
            variant_a_results = []
            variant_b_results = []
            
            # Run both variants on all test cases
            for i, test_case in enumerate(test_cases):
                try:
                    # Run variant A
                    response_a = await variant_a_function(
                        test_case["query"],
                        test_case.get("context", [])
                    )
                    
                    evaluation_a = await self.evaluate_response(
                        test_case["query"],
                        response_a["response"],
                        response_a.get("context", []),
                        test_case.get("expected_answer"),
                        assistant_type
                    )
                    
                    variant_a_results.append({
                        "test_case_id": test_case.get("id", f"test_{i}"),
                        "response": response_a["response"],
                        "evaluation": evaluation_a
                    })
                    
                    # Run variant B
                    response_b = await variant_b_function(
                        test_case["query"],
                        test_case.get("context", [])
                    )
                    
                    evaluation_b = await self.evaluate_response(
                        test_case["query"],
                        response_b["response"],
                        response_b.get("context", []),
                        test_case.get("expected_answer"),
                        assistant_type
                    )
                    
                    variant_b_results.append({
                        "test_case_id": test_case.get("id", f"test_{i}"),
                        "response": response_b["response"],
                        "evaluation": evaluation_b
                    })
                    
                except Exception as e:
                    logger.error(f"Error in A/B test case {i}", exc_info=e)
            
            # Calculate A/B test statistics
            ab_stats = await self._calculate_ab_statistics(variant_a_results, variant_b_results)
            
            return {
                "test_name": test_name,
                "assistant_type": assistant_type,
                "timestamp": datetime.utcnow().isoformat(),
                "total_test_cases": len(test_cases),
                "variant_a_results": variant_a_results,
                "variant_b_results": variant_b_results,
                "statistics": ab_stats,
                "winner": ab_stats["winner"],
                "confidence": ab_stats["confidence"]
            }
            
        except Exception as e:
            logger.error("Error in A/B testing", exc_info=e)
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _evaluate_faithfulness(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Evaluate faithfulness - how well the response is grounded in the context.
        """
        try:
            if not context:
                return {"score": 0.0, "reason": "No context provided"}
            
            context_text = "\n\n".join([doc.get("content", "") for doc in context])
            
            faithfulness_prompt = f"""
            Evaluate how well the following response is grounded in the provided context.
            Rate faithfulness on a scale of 0.0 to 1.0, where:
            - 1.0 = Completely faithful, all claims supported by context
            - 0.8 = Mostly faithful, minor unsupported details
            - 0.6 = Moderately faithful, some unsupported claims
            - 0.4 = Low faithfulness, many unsupported claims
            - 0.2 = Poor faithfulness, mostly unsupported
            - 0.0 = Not faithful, contradicts or ignores context
            
            Query: "{query}"
            
            Response: "{response}"
            
            Context: {context_text[:2000]}...
            
            Provide your evaluation in JSON format:
            {{
                "score": <0.0-1.0>,
                "reasoning": "<explanation>",
                "supported_claims": ["<list>"],
                "unsupported_claims": ["<list>"]
            }}
            """
            
            result = await self.llm_service.generate_response(
                faithfulness_prompt,
                max_tokens=500,
                temperature=0.1
            )
            
            return json.loads(result)
            
        except Exception as e:
            logger.error("Error evaluating faithfulness", exc_info=e)
            return {"score": 0.0, "error": str(e)}
    
    async def _evaluate_answer_relevancy(
        self,
        query: str,
        response: str
    ) -> Dict[str, Any]:
        """
        Evaluate answer relevancy - how well the response addresses the query.
        """
        try:
            relevancy_prompt = f"""
            Evaluate how relevant the following response is to the given query.
            Rate relevancy on a scale of 0.0 to 1.0, where:
            - 1.0 = Perfectly relevant, directly addresses all aspects
            - 0.8 = Highly relevant, addresses most aspects
            - 0.6 = Moderately relevant, addresses some aspects
            - 0.4 = Low relevancy, partially addresses query
            - 0.2 = Poor relevancy, barely addresses query
            - 0.0 = Not relevant, doesn't address query
            
            Query: "{query}"
            
            Response: "{response}"
            
            Provide your evaluation in JSON format:
            {{
                "score": <0.0-1.0>,
                "reasoning": "<explanation>",
                "addressed_aspects": ["<list>"],
                "missing_aspects": ["<list>"]
            }}
            """
            
            result = await self.llm_service.generate_response(
                relevancy_prompt,
                max_tokens=400,
                temperature=0.1
            )
            
            return json.loads(result)
            
        except Exception as e:
            logger.error("Error evaluating answer relevancy", exc_info=e)
            return {"score": 0.0, "error": str(e)}
    
    async def _evaluate_context_precision(
        self,
        query: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Evaluate context precision - how relevant the retrieved context is.
        """
        try:
            if not context:
                return {"score": 0.0, "reason": "No context provided"}
            
            relevant_docs = 0
            total_docs = len(context)
            
            for doc in context:
                # Simple relevance check based on keyword overlap
                query_words = set(query.lower().split())
                doc_words = set(doc.get("content", "").lower().split())
                overlap = len(query_words.intersection(doc_words))
                
                if overlap >= 2:  # At least 2 overlapping words
                    relevant_docs += 1
            
            precision_score = relevant_docs / total_docs if total_docs > 0 else 0.0
            
            return {
                "score": precision_score,
                "reasoning": f"Found {relevant_docs} relevant documents out of {total_docs}",
                "relevant_documents": relevant_docs,
                "total_documents": total_docs
            }
            
        except Exception as e:
            logger.error("Error evaluating context precision", exc_info=e)
            return {"score": 0.0, "error": str(e)}
    
    async def _evaluate_context_recall(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Evaluate context recall - how much relevant context was retrieved.
        """
        try:
            if not context:
                return {"score": 0.0, "reason": "No context provided"}
            
            # Check if response uses information from context
            response_words = set(response.lower().split())
            context_coverage = 0
            
            for doc in context:
                doc_words = set(doc.get("content", "").lower().split())
                overlap = len(response_words.intersection(doc_words))
                
                if overlap >= 3:  # Response uses content from this document
                    context_coverage += 1
            
            recall_score = context_coverage / len(context) if context else 0.0
            
            return {
                "score": recall_score,
                "reasoning": f"Response uses content from {context_coverage} out of {len(context)} documents",
                "used_documents": context_coverage,
                "total_documents": len(context)
            }
            
        except Exception as e:
            logger.error("Error evaluating context recall", exc_info=e)
            return {"score": 0.0, "error": str(e)}
    
    async def _evaluate_hallucination_rate(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Evaluate hallucination rate using the hallucination detector.
        """
        try:
            hallucination_result = await self.hallucination_detector.detect_hallucination(
                query, response, context
            )
            
            # Convert hallucination level to score (invert scale)
            level_to_score = {
                0: 1.0,  # No hallucination
                1: 0.8,  # Low hallucination
                2: 0.6,  # Medium hallucination
                3: 0.3,  # High hallucination
                4: 0.0   # Critical hallucination
            }
            
            hallucination_level = hallucination_result.get("hallucination_level", 2)
            score = level_to_score.get(hallucination_level, 0.5)
            
            return {
                "score": score,
                "hallucination_level": hallucination_level,
                "reasoning": f"Hallucination level: {hallucination_level}",
                "details": hallucination_result.get("details", {}),
                "warnings": hallucination_result.get("warnings", [])
            }
            
        except Exception as e:
            logger.error("Error evaluating hallucination rate", exc_info=e)
            return {"score": 0.5, "error": str(e)}
    
    async def _evaluate_response_quality(
        self,
        query: str,
        response: str,
        ground_truth: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate overall response quality including clarity, completeness, and helpfulness.
        """
        try:
            quality_prompt = f"""
            Evaluate the overall quality of the following response.
            Consider clarity, completeness, helpfulness, and structure.
            Rate quality on a scale of 0.0 to 1.0.
            
            Query: "{query}"
            
            Response: "{response}"
            
            {"Ground Truth: " + ground_truth if ground_truth else ""}
            
            Provide your evaluation in JSON format:
            {{
                "score": <0.0-1.0>,
                "reasoning": "<explanation>",
                "strengths": ["<list>"],
                "weaknesses": ["<list>"],
                "clarity": <0.0-1.0>,
                "completeness": <0.0-1.0>,
                "helpfulness": <0.0-1.0>
            }}
            """
            
            result = await self.llm_service.generate_response(
                quality_prompt,
                max_tokens=500,
                temperature=0.1
            )
            
            return json.loads(result)
            
        except Exception as e:
            logger.error("Error evaluating response quality", exc_info=e)
            return {"score": 0.0, "error": str(e)}
    
    async def _evaluate_semantic_similarity(
        self,
        response: str,
        ground_truth: str
    ) -> Dict[str, Any]:
        """
        Evaluate semantic similarity between response and ground truth.
        """
        try:
            # Get embeddings for both texts
            response_embedding = await self.llm_service.create_embeddings([response])
            ground_truth_embedding = await self.llm_service.create_embeddings([ground_truth])
            
            # Calculate cosine similarity
            import numpy as np
            
            def cosine_similarity(a, b):
                return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
            
            similarity = cosine_similarity(
                response_embedding[0],
                ground_truth_embedding[0]
            )
            
            return {
                "score": float(similarity),
                "reasoning": f"Cosine similarity: {similarity:.3f}",
                "similarity_type": "semantic"
            }
            
        except Exception as e:
            logger.error("Error evaluating semantic similarity", exc_info=e)
            return {"score": 0.0, "error": str(e)}
    
    async def _calculate_overall_score(self, metrics: Dict[str, Any]) -> float:
        """
        Calculate weighted overall score from individual metrics.
        """
        try:
            total_score = 0.0
            total_weight = 0.0
            
            for metric_name, metric_config in self.metrics_config.items():
                if metric_name in metrics and "score" in metrics[metric_name]:
                    score = metrics[metric_name]["score"]
                    weight = metric_config["weight"]
                    
                    total_score += score * weight
                    total_weight += weight
            
            return total_score / total_weight if total_weight > 0 else 0.0
            
        except Exception as e:
            logger.error("Error calculating overall score", exc_info=e)
            return 0.0
    
    def _get_grade(self, score: float) -> str:
        """Convert numerical score to letter grade."""
        if score >= 0.9:
            return "A+"
        elif score >= 0.85:
            return "A"
        elif score >= 0.8:
            return "A-"
        elif score >= 0.75:
            return "B+"
        elif score >= 0.7:
            return "B"
        elif score >= 0.65:
            return "B-"
        elif score >= 0.6:
            return "C+"
        elif score >= 0.55:
            return "C"
        elif score >= 0.5:
            return "C-"
        elif score >= 0.4:
            return "D"
        else:
            return "F"
    
    async def _generate_recommendations(self, metrics: Dict[str, Any]) -> List[str]:
        """
        Generate improvement recommendations based on evaluation metrics.
        """
        recommendations = []
        
        try:
            for metric_name, metric_config in self.metrics_config.items():
                if metric_name in metrics and "score" in metrics[metric_name]:
                    score = metrics[metric_name]["score"]
                    threshold = metric_config["threshold"]
                    
                    if score < threshold:
                        if metric_name == "faithfulness":
                            recommendations.append("Improve grounding in source documents")
                        elif metric_name == "answer_relevancy":
                            recommendations.append("Focus more directly on the user's question")
                        elif metric_name == "context_precision":
                            recommendations.append("Improve document retrieval relevance")
                        elif metric_name == "context_recall":
                            recommendations.append("Retrieve more comprehensive context")
                        elif metric_name == "hallucination_rate":
                            recommendations.append("Reduce unsupported claims and improve fact-checking")
                        elif metric_name == "response_quality":
                            recommendations.append("Improve response clarity and completeness")
            
            if not recommendations:
                recommendations.append("Excellent performance across all metrics!")
            
        except Exception as e:
            logger.error("Error generating recommendations", exc_info=e)
            recommendations.append("Unable to generate specific recommendations")
        
        return recommendations
    
    async def _calculate_benchmark_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate statistics for benchmark evaluation results.
        """
        try:
            total_cases = len(results)
            passed_cases = sum(1 for r in results if r.get("passed", False))
            
            scores = []
            for result in results:
                if "evaluation" in result and "overall_score" in result["evaluation"]:
                    scores.append(result["evaluation"]["overall_score"])
            
            if scores:
                avg_score = statistics.mean(scores)
                median_score = statistics.median(scores)
                std_dev = statistics.stdev(scores) if len(scores) > 1 else 0.0
            else:
                avg_score = median_score = std_dev = 0.0
            
            return {
                "total_test_cases": total_cases,
                "passed_cases": passed_cases,
                "pass_rate": passed_cases / total_cases if total_cases > 0 else 0.0,
                "average_score": avg_score,
                "median_score": median_score,
                "standard_deviation": std_dev,
                "min_score": min(scores) if scores else 0.0,
                "max_score": max(scores) if scores else 0.0
            }
            
        except Exception as e:
            logger.error("Error calculating benchmark statistics", exc_info=e)
            return {"error": str(e)}
    
    async def _calculate_ab_statistics(
        self,
        variant_a_results: List[Dict[str, Any]],
        variant_b_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate A/B test statistics and determine winner.
        """
        try:
            # Extract scores
            scores_a = [r["evaluation"]["overall_score"] for r in variant_a_results 
                       if "evaluation" in r and "overall_score" in r["evaluation"]]
            scores_b = [r["evaluation"]["overall_score"] for r in variant_b_results 
                       if "evaluation" in r and "overall_score" in r["evaluation"]]
            
            if not scores_a or not scores_b:
                return {"error": "Insufficient data for A/B comparison"}
            
            avg_a = statistics.mean(scores_a)
            avg_b = statistics.mean(scores_b)
            
            # Simple statistical significance test (t-test approximation)
            if len(scores_a) > 1 and len(scores_b) > 1:
                std_a = statistics.stdev(scores_a)
                std_b = statistics.stdev(scores_b)
                
                # Calculate effect size
                pooled_std = ((std_a ** 2 + std_b ** 2) / 2) ** 0.5
                effect_size = abs(avg_a - avg_b) / pooled_std if pooled_std > 0 else 0
                
                # Simple confidence calculation
                confidence = min(0.99, effect_size * 0.3)
            else:
                confidence = 0.0
            
            # Determine winner
            if abs(avg_a - avg_b) < 0.01:
                winner = "tie"
            elif avg_a > avg_b:
                winner = "variant_a"
            else:
                winner = "variant_b"
            
            return {
                "variant_a_average": avg_a,
                "variant_b_average": avg_b,
                "difference": avg_a - avg_b,
                "winner": winner,
                "confidence": confidence,
                "variant_a_scores": scores_a,
                "variant_b_scores": scores_b
            }
            
        except Exception as e:
            logger.error("Error calculating A/B statistics", exc_info=e)
            return {"error": str(e)}
    
    def _load_legal_benchmarks(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load legal domain benchmark datasets."""
        return {
            "contract_analysis": [
                {
                    "id": "legal_001",
                    "query": "What are the key termination clauses in this contract?",
                    "context": [{"content": "Sample contract with termination clauses..."}],
                    "expected_answer": "The contract contains standard termination clauses..."
                },
                # Add more legal test cases
            ]
        }
    
    def _load_medical_benchmarks(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load medical domain benchmark datasets."""
        return {
            "literature_review": [
                {
                    "id": "medical_001",
                    "query": "What are the side effects of this medication?",
                    "context": [{"content": "Medical literature about medication..."}],
                    "expected_answer": "Common side effects include..."
                },
                # Add more medical test cases
            ]
        }
    
    def _load_financial_benchmarks(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load financial domain benchmark datasets."""
        return {
            "financial_analysis": [
                {
                    "id": "financial_001",
                    "query": "What is the company's debt-to-equity ratio?",
                    "context": [{"content": "Financial statements and data..."}],
                    "expected_answer": "The debt-to-equity ratio is..."
                },
                # Add more financial test cases
            ]
        }
    
    def _get_default_benchmark(self, assistant_type: str) -> List[Dict[str, Any]]:
        """Get default benchmark for assistant type."""
        benchmarks = self.benchmark_datasets.get(assistant_type, {})
        if benchmarks:
            # Return first available benchmark
            return list(benchmarks.values())[0]
        return []