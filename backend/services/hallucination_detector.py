"""
5-Level Hallucination Detection System for AI Assistant Framework.
Implements citation requirements, confidence scoring, fact verification,
consistency checking, and LLM-as-judge evaluation.
"""

import re
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import asyncio
from collections import defaultdict

from core.config import get_settings
from core.logging_config import get_logger
from core.base_classes import BaseHallucinationDetector, HallucinationLevel
from services.llm_service import LLMService

settings = get_settings()
logger = get_logger(__name__)


class HallucinationDetector(BaseHallucinationDetector):
    """
    5-Level hallucination detection system.
    
    Level 0 (NONE): No hallucination detected
    Level 1 (LOW): Minor inconsistencies or unsupported claims
    Level 2 (MEDIUM): Moderate hallucinations with some factual errors
    Level 3 (HIGH): Significant hallucinations with major factual errors
    Level 4 (CRITICAL): Severe hallucinations with dangerous misinformation
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.llm_service = LLMService()
        
        # Detection thresholds
        self.thresholds = {
            "citation_coverage": 0.7,  # Minimum citation coverage
            "confidence_threshold": 0.6,  # Minimum confidence score
            "consistency_threshold": 0.8,  # Minimum consistency score
            "fact_verification_threshold": 0.7,  # Minimum fact verification score
        }
        
        # Update thresholds from config
        self.thresholds.update(config.get("thresholds", {}))
        
    async def detect_hallucination(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]],
        citations: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Comprehensive hallucination detection across all 5 levels.
        """
        try:
            start_time = datetime.utcnow()
            
            # Initialize results
            detection_results = {
                "hallucination_level": HallucinationLevel.NONE.value,
                "overall_score": 1.0,
                "confidence": 1.0,
                "details": {},
                "warnings": [],
                "timestamp": start_time.isoformat()
            }
            
            # Level 1: Citation Requirements
            citation_results = await self._check_citation_requirements(response, context, citations)
            detection_results["details"]["citation_analysis"] = citation_results
            
            # Level 2: Confidence Scoring
            confidence_results = await self._analyze_confidence_indicators(response, query, context)
            detection_results["details"]["confidence_analysis"] = confidence_results
            
            # Level 3: Fact Verification
            fact_results = await self._verify_factual_claims(response, context)
            detection_results["details"]["fact_verification"] = fact_results
            
            # Level 4: Consistency Checking
            consistency_results = await self._check_consistency(response, context, query)
            detection_results["details"]["consistency_analysis"] = consistency_results
            
            # Level 5: LLM-as-Judge
            llm_judge_results = await self._llm_judge_evaluation(query, response, context)
            detection_results["details"]["llm_judge"] = llm_judge_results
            
            # Aggregate results and determine hallucination level
            final_assessment = await self._aggregate_detection_results(
                citation_results,
                confidence_results,
                fact_results,
                consistency_results,
                llm_judge_results
            )
            
            detection_results.update(final_assessment)
            
            # Calculate processing time
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            detection_results["processing_time"] = processing_time
            
            logger.info(
                "Hallucination detection completed",
                level=detection_results["hallucination_level"],
                score=detection_results["overall_score"],
                processing_time=processing_time
            )
            
            return detection_results
            
        except Exception as e:
            logger.error("Error in hallucination detection", exc_info=e)
            return {
                "hallucination_level": HallucinationLevel.MEDIUM.value,
                "overall_score": 0.5,
                "confidence": 0.0,
                "details": {"error": str(e)},
                "warnings": ["Detection system error occurred"],
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _check_citation_requirements(
        self,
        response: str,
        context: List[Dict[str, Any]],
        citations: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Level 1: Check citation requirements and coverage.
        """
        try:
            results = {
                "citation_coverage": 0.0,
                "missing_citations": [],
                "invalid_citations": [],
                "citation_quality": 0.0,
                "factual_claims_count": 0,
                "cited_claims_count": 0
            }
            
            # Extract factual claims from response
            factual_claims = await self._extract_factual_claims(response)
            results["factual_claims_count"] = len(factual_claims)
            
            if not factual_claims:
                results["citation_coverage"] = 1.0
                results["citation_quality"] = 1.0
                return results
            
            # Check if citations are provided
            if not citations:
                citations = await self._extract_implicit_citations(response, context)
            
            # Verify each factual claim has appropriate citation
            cited_claims = 0
            for claim in factual_claims:
                if await self._claim_has_citation(claim, citations, context):
                    cited_claims += 1
                else:
                    results["missing_citations"].append(claim)
            
            results["cited_claims_count"] = cited_claims
            results["citation_coverage"] = cited_claims / len(factual_claims) if factual_claims else 1.0
            
            # Verify citation validity
            valid_citations = 0
            for citation in citations:
                if await self._verify_citation_validity(citation, context):
                    valid_citations += 1
                else:
                    results["invalid_citations"].append(citation)
            
            results["citation_quality"] = valid_citations / len(citations) if citations else 0.0
            
            return results
            
        except Exception as e:
            logger.error("Error in citation requirements check", exc_info=e)
            return {"error": str(e)}
    
    async def _analyze_confidence_indicators(
        self,
        response: str,
        query: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Level 2: Analyze confidence indicators in the response.
        """
        try:
            results = {
                "confidence_score": 0.0,
                "uncertainty_indicators": [],
                "overconfidence_indicators": [],
                "hedging_phrases": [],
                "definitive_statements": []
            }
            
            # Uncertainty indicators
            uncertainty_patterns = [
                r'\b(?:might|may|could|possibly|perhaps|maybe|likely|probably)\b',
                r'\b(?:seems?|appears?|suggests?|indicates?)\b',
                r'\b(?:uncertain|unclear|ambiguous|debatable)\b',
                r'\b(?:I think|I believe|in my opinion)\b'
            ]
            
            # Overconfidence indicators
            overconfidence_patterns = [
                r'\b(?:definitely|certainly|absolutely|undoubtedly|without question)\b',
                r'\b(?:always|never|all|none|every|completely)\b',
                r'\b(?:proven|established|confirmed|verified)\b'
            ]
            
            # Count uncertainty indicators
            uncertainty_count = 0
            for pattern in uncertainty_patterns:
                matches = re.findall(pattern, response, re.IGNORECASE)
                uncertainty_count += len(matches)
                if matches:
                    results["uncertainty_indicators"].extend(matches)
            
            # Count overconfidence indicators
            overconfidence_count = 0
            for pattern in overconfidence_patterns:
                matches = re.findall(pattern, response, re.IGNORECASE)
                overconfidence_count += len(matches)
                if matches:
                    results["overconfidence_indicators"].extend(matches)
            
            # Calculate confidence score based on balance
            total_indicators = uncertainty_count + overconfidence_count
            if total_indicators == 0:
                confidence_score = 0.7  # Neutral confidence
            else:
                # Balanced uncertainty is good, too much overconfidence is bad
                uncertainty_ratio = uncertainty_count / total_indicators
                if uncertainty_ratio > 0.8:
                    confidence_score = 0.4  # Too uncertain
                elif uncertainty_ratio < 0.2:
                    confidence_score = 0.3  # Too overconfident
                else:
                    confidence_score = 0.8  # Good balance
            
            # Adjust based on context support
            context_support = await self._calculate_context_support(response, context)
            confidence_score = (confidence_score + context_support) / 2
            
            results["confidence_score"] = confidence_score
            
            return results
            
        except Exception as e:
            logger.error("Error in confidence analysis", exc_info=e)
            return {"error": str(e)}
    
    async def _verify_factual_claims(
        self,
        response: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Level 3: Verify factual claims against source documents.
        """
        try:
            results = {
                "verification_score": 0.0,
                "verified_claims": [],
                "unverified_claims": [],
                "contradicted_claims": [],
                "total_claims": 0
            }
            
            # Extract factual claims
            factual_claims = await self._extract_factual_claims(response)
            results["total_claims"] = len(factual_claims)
            
            if not factual_claims:
                results["verification_score"] = 1.0
                return results
            
            # Verify each claim against context
            verified_count = 0
            for claim in factual_claims:
                verification_result = await self._verify_claim_against_context(claim, context)
                
                if verification_result["status"] == "verified":
                    verified_count += 1
                    results["verified_claims"].append({
                        "claim": claim,
                        "evidence": verification_result["evidence"]
                    })
                elif verification_result["status"] == "contradicted":
                    results["contradicted_claims"].append({
                        "claim": claim,
                        "contradiction": verification_result["evidence"]
                    })
                else:
                    results["unverified_claims"].append(claim)
            
            results["verification_score"] = verified_count / len(factual_claims)
            
            return results
            
        except Exception as e:
            logger.error("Error in fact verification", exc_info=e)
            return {"error": str(e)}
    
    async def _check_consistency(
        self,
        response: str,
        context: List[Dict[str, Any]],
        query: str
    ) -> Dict[str, Any]:
        """
        Level 4: Check internal consistency and coherence.
        """
        try:
            results = {
                "consistency_score": 0.0,
                "internal_contradictions": [],
                "logical_inconsistencies": [],
                "coherence_score": 0.0,
                "relevance_score": 0.0
            }
            
            # Check internal contradictions
            contradictions = await self._find_internal_contradictions(response)
            results["internal_contradictions"] = contradictions
            
            # Check logical consistency
            logical_issues = await self._check_logical_consistency(response)
            results["logical_inconsistencies"] = logical_issues
            
            # Calculate coherence score
            coherence_score = await self._calculate_coherence_score(response)
            results["coherence_score"] = coherence_score
            
            # Calculate relevance to query
            relevance_score = await self._calculate_query_relevance(response, query)
            results["relevance_score"] = relevance_score
            
            # Overall consistency score
            consistency_factors = [
                1.0 - (len(contradictions) * 0.2),  # Penalty for contradictions
                1.0 - (len(logical_issues) * 0.15),  # Penalty for logical issues
                coherence_score,
                relevance_score
            ]
            
            results["consistency_score"] = max(0.0, sum(consistency_factors) / len(consistency_factors))
            
            return results
            
        except Exception as e:
            logger.error("Error in consistency check", exc_info=e)
            return {"error": str(e)}
    
    async def _llm_judge_evaluation(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Level 5: LLM-as-judge evaluation for hallucination detection.
        """
        try:
            # Prepare context summary
            context_summary = "\n\n".join([
                f"Source {i+1}: {doc.get('content', '')[:500]}..."
                for i, doc in enumerate(context[:5])
            ])
            
            judge_prompt = f"""
            You are an expert evaluator tasked with detecting hallucinations in AI responses.
            
            Query: "{query}"
            
            Response to evaluate: "{response}"
            
            Available context/sources:
            {context_summary}
            
            Please evaluate the response for hallucinations on a scale of 0-4:
            0 = No hallucination (fully supported by sources)
            1 = Minor unsupported claims (mostly accurate)
            2 = Moderate hallucination (some factual errors)
            3 = Major hallucination (significant factual errors)
            4 = Severe hallucination (dangerous misinformation)
            
            Provide your evaluation in JSON format:
            {{
                "hallucination_level": <0-4>,
                "confidence": <0.0-1.0>,
                "reasoning": "<detailed explanation>",
                "specific_issues": ["<list of specific problems>"],
                "supported_claims": ["<list of well-supported claims>"],
                "unsupported_claims": ["<list of unsupported claims>"]
            }}
            """
            
            response_text = await self.llm_service.generate_response(
                judge_prompt,
                max_tokens=1000,
                temperature=0.1
            )
            
            # Parse JSON response
            try:
                judge_results = json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback parsing
                judge_results = await self._parse_judge_response_fallback(response_text)
            
            return judge_results
            
        except Exception as e:
            logger.error("Error in LLM judge evaluation", exc_info=e)
            return {
                "hallucination_level": 2,
                "confidence": 0.0,
                "reasoning": f"Evaluation error: {str(e)}",
                "specific_issues": ["Evaluation system error"],
                "supported_claims": [],
                "unsupported_claims": []
            }
    
    async def _aggregate_detection_results(
        self,
        citation_results: Dict[str, Any],
        confidence_results: Dict[str, Any],
        fact_results: Dict[str, Any],
        consistency_results: Dict[str, Any],
        llm_judge_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Aggregate all detection results into final assessment.
        """
        try:
            # Extract scores
            citation_score = citation_results.get("citation_coverage", 0.0)
            confidence_score = confidence_results.get("confidence_score", 0.0)
            fact_score = fact_results.get("verification_score", 0.0)
            consistency_score = consistency_results.get("consistency_score", 0.0)
            judge_level = llm_judge_results.get("hallucination_level", 2)
            judge_confidence = llm_judge_results.get("confidence", 0.0)
            
            # Calculate weighted overall score
            weights = {
                "citation": 0.2,
                "confidence": 0.15,
                "fact": 0.25,
                "consistency": 0.2,
                "judge": 0.2
            }
            
            # Convert judge level to score (invert scale)
            judge_score = 1.0 - (judge_level / 4.0)
            
            overall_score = (
                citation_score * weights["citation"] +
                confidence_score * weights["confidence"] +
                fact_score * weights["fact"] +
                consistency_score * weights["consistency"] +
                judge_score * weights["judge"]
            )
            
            # Determine hallucination level based on overall score and individual factors
            hallucination_level = HallucinationLevel.NONE
            warnings = []
            
            # Critical issues (Level 4)
            if (fact_score < 0.3 or 
                len(fact_results.get("contradicted_claims", [])) > 0 or
                judge_level >= 4):
                hallucination_level = HallucinationLevel.CRITICAL
                warnings.append("Critical factual errors or dangerous misinformation detected")
            
            # High issues (Level 3)
            elif (overall_score < 0.4 or 
                  fact_score < 0.5 or 
                  consistency_score < 0.5 or
                  judge_level >= 3):
                hallucination_level = HallucinationLevel.HIGH
                warnings.append("Significant hallucinations with major factual errors")
            
            # Medium issues (Level 2)
            elif (overall_score < 0.6 or 
                  citation_score < self.thresholds["citation_coverage"] or
                  fact_score < self.thresholds["fact_verification_threshold"] or
                  judge_level >= 2):
                hallucination_level = HallucinationLevel.MEDIUM
                warnings.append("Moderate hallucinations with some factual errors")
            
            # Low issues (Level 1)
            elif (overall_score < 0.8 or 
                  confidence_score < self.thresholds["confidence_threshold"] or
                  judge_level >= 1):
                hallucination_level = HallucinationLevel.LOW
                warnings.append("Minor inconsistencies or unsupported claims")
            
            # Add specific warnings
            if citation_score < self.thresholds["citation_coverage"]:
                warnings.append(f"Low citation coverage: {citation_score:.2f}")
            
            if len(fact_results.get("unverified_claims", [])) > 0:
                warnings.append(f"Unverified claims: {len(fact_results.get('unverified_claims', []))}")
            
            if len(consistency_results.get("internal_contradictions", [])) > 0:
                warnings.append("Internal contradictions detected")
            
            return {
                "hallucination_level": hallucination_level.value,
                "overall_score": overall_score,
                "confidence": judge_confidence,
                "warnings": warnings,
                "component_scores": {
                    "citation": citation_score,
                    "confidence": confidence_score,
                    "fact_verification": fact_score,
                    "consistency": consistency_score,
                    "llm_judge": judge_score
                }
            }
            
        except Exception as e:
            logger.error("Error aggregating detection results", exc_info=e)
            return {
                "hallucination_level": HallucinationLevel.MEDIUM.value,
                "overall_score": 0.5,
                "confidence": 0.0,
                "warnings": ["Error in result aggregation"],
                "component_scores": {}
            }
    
    async def verify_citations(
        self,
        response: str,
        citations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Verify that citations support the claims in the response.
        """
        try:
            results = {
                "citation_accuracy": 0.0,
                "verified_citations": [],
                "invalid_citations": [],
                "missing_citations": [],
                "total_citations": len(citations)
            }
            
            if not citations:
                return results
            
            verified_count = 0
            for citation in citations:
                verification = await self._verify_single_citation(response, citation)
                
                if verification["valid"]:
                    verified_count += 1
                    results["verified_citations"].append({
                        "citation": citation,
                        "verification": verification
                    })
                else:
                    results["invalid_citations"].append({
                        "citation": citation,
                        "reason": verification["reason"]
                    })
            
            results["citation_accuracy"] = verified_count / len(citations)
            
            return results
            
        except Exception as e:
            logger.error("Error verifying citations", exc_info=e)
            return {"error": str(e)}
    
    # Helper methods
    
    async def _extract_factual_claims(self, text: str) -> List[str]:
        """Extract factual claims from text."""
        # Use LLM to extract factual claims
        prompt = f"""
        Extract factual claims from the following text. Return only objective, verifiable statements.
        Ignore opinions, questions, and subjective statements.
        
        Text: "{text}"
        
        Return claims as a JSON list of strings.
        """
        
        try:
            response = await self.llm_service.generate_response(prompt, max_tokens=500, temperature=0.1)
            claims = json.loads(response)
            return claims if isinstance(claims, list) else []
        except:
            # Fallback: simple sentence extraction
            sentences = re.split(r'[.!?]+', text)
            return [s.strip() for s in sentences if len(s.strip()) > 20]
    
    async def _claim_has_citation(
        self,
        claim: str,
        citations: List[Dict[str, Any]],
        context: List[Dict[str, Any]]
    ) -> bool:
        """Check if a claim has appropriate citation."""
        # Simple implementation - check if claim content appears in cited sources
        for citation in citations:
            citation_id = citation.get("id", "")
            for doc in context:
                if doc.get("id") == citation_id:
                    if any(word in doc.get("content", "").lower() 
                          for word in claim.lower().split() if len(word) > 3):
                        return True
        return False
    
    async def _verify_citation_validity(
        self,
        citation: Dict[str, Any],
        context: List[Dict[str, Any]]
    ) -> bool:
        """Verify if citation points to valid source."""
        citation_id = citation.get("id", "")
        return any(doc.get("id") == citation_id for doc in context)
    
    async def _calculate_context_support(
        self,
        response: str,
        context: List[Dict[str, Any]]
    ) -> float:
        """Calculate how well the response is supported by context."""
        if not context:
            return 0.0
        
        # Simple overlap calculation
        response_words = set(response.lower().split())
        context_words = set()
        
        for doc in context:
            context_words.update(doc.get("content", "").lower().split())
        
        if not context_words:
            return 0.0
        
        overlap = len(response_words.intersection(context_words))
        return min(1.0, overlap / len(response_words))
    
    async def _verify_claim_against_context(
        self,
        claim: str,
        context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Verify a specific claim against context documents."""
        # Use LLM to verify claim
        context_text = "\n\n".join([doc.get("content", "")[:500] for doc in context[:3]])
        
        prompt = f"""
        Verify if the following claim is supported by the provided context.
        
        Claim: "{claim}"
        
        Context:
        {context_text}
        
        Respond with JSON:
        {{
            "status": "verified|unverified|contradicted",
            "evidence": "supporting or contradicting evidence",
            "confidence": 0.0-1.0
        }}
        """
        
        try:
            response = await self.llm_service.generate_response(prompt, max_tokens=200, temperature=0.1)
            return json.loads(response)
        except:
            return {"status": "unverified", "evidence": "", "confidence": 0.0}
    
    async def _find_internal_contradictions(self, text: str) -> List[Dict[str, Any]]:
        """Find internal contradictions in text."""
        # Simple implementation - would need more sophisticated NLP
        sentences = re.split(r'[.!?]+', text)
        contradictions = []
        
        # Look for obvious contradictory patterns
        contradiction_patterns = [
            (r'\bnot\b.*\bis\b', r'\bis\b.*\bnot\b'),
            (r'\balways\b', r'\bnever\b'),
            (r'\ball\b', r'\bnone\b'),
        ]
        
        for i, sent1 in enumerate(sentences):
            for j, sent2 in enumerate(sentences[i+1:], i+1):
                for pos_pattern, neg_pattern in contradiction_patterns:
                    if (re.search(pos_pattern, sent1, re.IGNORECASE) and 
                        re.search(neg_pattern, sent2, re.IGNORECASE)):
                        contradictions.append({
                            "sentence1": sent1.strip(),
                            "sentence2": sent2.strip(),
                            "type": "logical_contradiction"
                        })
        
        return contradictions
    
    async def _check_logical_consistency(self, text: str) -> List[str]:
        """Check for logical inconsistencies."""
        issues = []
        
        # Check for logical fallacies and inconsistencies
        if re.search(r'\b(?:all|every|always)\b.*\b(?:but|however|except)\b', text, re.IGNORECASE):
            issues.append("Overgeneralization followed by exception")
        
        if re.search(r'\b(?:never|none|no)\b.*\b(?:sometimes|occasionally)\b', text, re.IGNORECASE):
            issues.append("Absolute statement contradicted")
        
        return issues
    
    async def _calculate_coherence_score(self, text: str) -> float:
        """Calculate text coherence score."""
        # Simple coherence metrics
        sentences = re.split(r'[.!?]+', text)
        if len(sentences) < 2:
            return 1.0
        
        # Check for transition words and logical flow
        transition_words = ['however', 'therefore', 'furthermore', 'moreover', 'consequently']
        transition_count = sum(1 for word in transition_words if word in text.lower())
        
        # Basic coherence score based on transitions and sentence length variation
        coherence_score = min(1.0, (transition_count / len(sentences)) + 0.5)
        return coherence_score
    
    async def _calculate_query_relevance(self, response: str, query: str) -> float:
        """Calculate how relevant the response is to the query."""
        query_words = set(query.lower().split())
        response_words = set(response.lower().split())
        
        if not query_words:
            return 1.0
        
        overlap = len(query_words.intersection(response_words))
        return overlap / len(query_words)
    
    async def _parse_judge_response_fallback(self, response_text: str) -> Dict[str, Any]:
        """Fallback parser for LLM judge response."""
        # Extract hallucination level
        level_match = re.search(r'hallucination_level["\s:]*(\d)', response_text)
        level = int(level_match.group(1)) if level_match else 2
        
        # Extract confidence
        conf_match = re.search(r'confidence["\s:]*(0\.\d+|1\.0)', response_text)
        confidence = float(conf_match.group(1)) if conf_match else 0.5
        
        return {
            "hallucination_level": level,
            "confidence": confidence,
            "reasoning": "Fallback parsing used",
            "specific_issues": [],
            "supported_claims": [],
            "unsupported_claims": []
        }
    
    async def _extract_implicit_citations(
        self,
        response: str,
        context: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Extract implicit citations from response based on context overlap."""
        citations = []
        
        for i, doc in enumerate(context):
            doc_content = doc.get("content", "").lower()
            response_lower = response.lower()
            
            # Check for significant word overlap
            doc_words = set(doc_content.split())
            response_words = set(response_lower.split())
            overlap = len(doc_words.intersection(response_words))
            
            if overlap > 5:  # Threshold for implicit citation
                citations.append({
                    "id": doc.get("id", f"doc_{i}"),
                    "title": doc.get("title", f"Document {i+1}"),
                    "confidence": min(1.0, overlap / 20)
                })
        
        return citations
    
    async def _verify_single_citation(
        self,
        response: str,
        citation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Verify a single citation."""
        # Basic verification - check if citation has required fields
        required_fields = ["id", "title"]
        missing_fields = [field for field in required_fields if field not in citation]
        
        if missing_fields:
            return {
                "valid": False,
                "reason": f"Missing required fields: {missing_fields}"
            }
        
        return {
            "valid": True,
            "reason": "Citation format valid"
        }