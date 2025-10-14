"""
Legal Contract Analyzer Assistant.
Specialized AI assistant for legal document analysis, contract review,
and legal research with domain-specific knowledge and safety measures.
"""

import re
import json
from typing import Dict, Any, List, Optional, AsyncGenerator
from datetime import datetime

from core.base_classes import BaseAssistant, ConversationContext, ResponseMetadata
from core.config import get_settings
from core.logging_config import get_logger
from services.llm_service import LLMService
from services.rag_service import RAGService
from services.hallucination_detector import HallucinationDetector

settings = get_settings()
logger = get_logger(__name__)


class LegalAssistant(BaseAssistant):
    """
    Legal Contract Analyzer Assistant.
    
    Specialized for:
    - Contract analysis and review
    - Legal document interpretation
    - Clause identification and explanation
    - Risk assessment
    - Compliance checking
    - Legal research assistance
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.assistant_type = "legal"
        self.llm_service = LLMService()
        self.rag_service = RAGService(config.get("rag", {}))
        self.hallucination_detector = HallucinationDetector(config.get("hallucination", {}))
        
        # Legal-specific configuration
        self.legal_config = {
            "max_contract_size": 50000,  # Maximum contract size in characters
            "risk_threshold": 0.7,  # Risk assessment threshold
            "confidence_threshold": 0.8,  # Minimum confidence for legal advice
            "citation_required": True,  # Always require citations for legal claims
            "disclaimer_required": True,  # Always include legal disclaimers
        }
        self.legal_config.update(config.get("legal_specific", {}))
        
        # Legal document types and patterns
        self.document_types = {
            "contract": ["agreement", "contract", "terms", "conditions"],
            "lease": ["lease", "rental", "tenancy"],
            "employment": ["employment", "job", "work", "employee"],
            "nda": ["non-disclosure", "confidentiality", "nda"],
            "license": ["license", "licensing", "permit"],
            "partnership": ["partnership", "joint venture", "collaboration"]
        }
        
        # Legal clause patterns
        self.clause_patterns = {
            "termination": r"(?i)(terminat|end|expir|dissolv)",
            "liability": r"(?i)(liabilit|responsibl|damages|indemnif)",
            "payment": r"(?i)(payment|fee|cost|price|compensation)",
            "intellectual_property": r"(?i)(intellectual property|copyright|trademark|patent|ip)",
            "confidentiality": r"(?i)(confidential|proprietary|non-disclosure|secret)",
            "dispute_resolution": r"(?i)(dispute|arbitration|mediation|litigation|court)",
            "force_majeure": r"(?i)(force majeure|act of god|unforeseeable)",
            "governing_law": r"(?i)(governing law|jurisdiction|applicable law)"
        }
        
        # Risk indicators
        self.risk_indicators = {
            "high": [
                "unlimited liability", "personal guarantee", "liquidated damages",
                "automatic renewal", "exclusive dealing", "non-compete"
            ],
            "medium": [
                "penalty", "forfeiture", "assignment", "modification",
                "waiver", "indemnification"
            ],
            "low": [
                "notice period", "standard terms", "mutual agreement",
                "reasonable efforts", "good faith"
            ]
        }
    
    async def process_message(
        self,
        message: str,
        context: ConversationContext,
        stream: bool = False
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process legal query with specialized legal analysis.
        """
        try:
            logger.info(
                "Processing legal query",
                user_id=context.user_id,
                session_id=context.session_id,
                message_length=len(message)
            )
            
            # Analyze query type
            query_analysis = await self._analyze_legal_query(message)
            
            # Retrieve relevant legal documents and precedents
            rag_results = await self.rag_service.search_documents(
                query=message,
                domain="legal",
                top_k=5,
                include_metadata=True
            )
            
            # Generate legal response
            if stream:
                async for chunk in self._generate_streaming_response(
                    message, context, query_analysis, rag_results
                ):
                    yield chunk
            else:
                response = await self._generate_complete_response(
                    message, context, query_analysis, rag_results
                )
                yield response
                
        except Exception as e:
            logger.error("Error processing legal message", exc_info=e)
            yield {
                "type": "error",
                "content": "I apologize, but I encountered an error while processing your legal query. Please try again or rephrase your question.",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _analyze_legal_query(self, query: str) -> Dict[str, Any]:
        """
        Analyze the legal query to determine intent and document type.
        """
        try:
            analysis = {
                "query_type": "general",
                "document_type": None,
                "legal_areas": [],
                "clauses_mentioned": [],
                "risk_level": "low",
                "requires_disclaimer": True
            }
            
            query_lower = query.lower()
            
            # Identify document type
            for doc_type, keywords in self.document_types.items():
                if any(keyword in query_lower for keyword in keywords):
                    analysis["document_type"] = doc_type
                    break
            
            # Identify mentioned clauses
            for clause_type, pattern in self.clause_patterns.items():
                if re.search(pattern, query):
                    analysis["clauses_mentioned"].append(clause_type)
            
            # Assess risk level based on content
            risk_score = 0
            for risk_level, indicators in self.risk_indicators.items():
                for indicator in indicators:
                    if indicator in query_lower:
                        if risk_level == "high":
                            risk_score += 3
                        elif risk_level == "medium":
                            risk_score += 2
                        else:
                            risk_score += 1
            
            if risk_score >= 6:
                analysis["risk_level"] = "high"
            elif risk_score >= 3:
                analysis["risk_level"] = "medium"
            
            # Determine query type
            if any(word in query_lower for word in ["analyze", "review", "examine"]):
                analysis["query_type"] = "analysis"
            elif any(word in query_lower for word in ["risk", "danger", "problem"]):
                analysis["query_type"] = "risk_assessment"
            elif any(word in query_lower for word in ["clause", "section", "provision"]):
                analysis["query_type"] = "clause_explanation"
            elif any(word in query_lower for word in ["compliance", "legal", "regulation"]):
                analysis["query_type"] = "compliance"
            
            return analysis
            
        except Exception as e:
            logger.error("Error analyzing legal query", exc_info=e)
            return {"query_type": "general", "requires_disclaimer": True}
    
    async def _generate_streaming_response(
        self,
        message: str,
        context: ConversationContext,
        query_analysis: Dict[str, Any],
        rag_results: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate streaming legal response.
        """
        try:
            # Build legal prompt
            legal_prompt = await self._build_legal_prompt(
                message, context, query_analysis, rag_results
            )
            
            # Stream response from LLM
            response_chunks = []
            async for chunk in self.llm_service.generate_streaming_response(
                legal_prompt,
                max_tokens=2000,
                temperature=0.1
            ):
                response_chunks.append(chunk)
                yield {
                    "type": "content",
                    "content": chunk,
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Complete response for analysis
            complete_response = "".join(response_chunks)
            
            # Perform hallucination detection
            hallucination_result = await self.hallucination_detector.detect_hallucination(
                message,
                complete_response,
                rag_results.get("documents", []),
                rag_results.get("citations", [])
            )
            
            # Add legal disclaimer if required
            if query_analysis.get("requires_disclaimer", True):
                disclaimer = self._get_legal_disclaimer()
                yield {
                    "type": "disclaimer",
                    "content": disclaimer,
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Send metadata
            metadata = ResponseMetadata(
                sources=rag_results.get("documents", []),
                confidence=hallucination_result.get("confidence", 0.8),
                processing_time=0.0,
                model_used=settings.DEFAULT_LLM_MODEL,
                additional_info={
                    "query_analysis": query_analysis,
                    "hallucination_check": hallucination_result,
                    "legal_areas": query_analysis.get("legal_areas", []),
                    "risk_level": query_analysis.get("risk_level", "low")
                }
            )
            
            yield {
                "type": "metadata",
                "metadata": metadata.dict(),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error("Error generating streaming legal response", exc_info=e)
            yield {
                "type": "error",
                "content": "Error generating legal response",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _generate_complete_response(
        self,
        message: str,
        context: ConversationContext,
        query_analysis: Dict[str, Any],
        rag_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate complete legal response.
        """
        try:
            start_time = datetime.utcnow()
            
            # Build legal prompt
            legal_prompt = await self._build_legal_prompt(
                message, context, query_analysis, rag_results
            )
            
            # Generate response
            response = await self.llm_service.generate_response(
                legal_prompt,
                max_tokens=2000,
                temperature=0.1
            )
            
            # Perform hallucination detection
            hallucination_result = await self.hallucination_detector.detect_hallucination(
                message,
                response,
                rag_results.get("documents", []),
                rag_results.get("citations", [])
            )
            
            # Add legal disclaimer if required
            if query_analysis.get("requires_disclaimer", True):
                disclaimer = self._get_legal_disclaimer()
                response += f"\n\n---\n\n{disclaimer}"
            
            # Calculate processing time
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Build metadata
            metadata = ResponseMetadata(
                sources=rag_results.get("documents", []),
                confidence=hallucination_result.get("confidence", 0.8),
                processing_time=processing_time,
                model_used=settings.DEFAULT_LLM_MODEL,
                additional_info={
                    "query_analysis": query_analysis,
                    "hallucination_check": hallucination_result,
                    "legal_areas": query_analysis.get("legal_areas", []),
                    "risk_level": query_analysis.get("risk_level", "low")
                }
            )
            
            return {
                "type": "complete",
                "content": response,
                "metadata": metadata.dict(),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error("Error generating complete legal response", exc_info=e)
            return {
                "type": "error",
                "content": "Error generating legal response",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _build_legal_prompt(
        self,
        message: str,
        context: ConversationContext,
        query_analysis: Dict[str, Any],
        rag_results: Dict[str, Any]
    ) -> str:
        """
        Build specialized legal prompt with context and safety measures.
        """
        try:
            # Get relevant documents
            documents = rag_results.get("documents", [])
            document_context = "\n\n".join([
                f"Document {i+1}: {doc.get('title', 'Untitled')}\n{doc.get('content', '')[:1000]}..."
                for i, doc in enumerate(documents[:3])
            ])
            
            # Build conversation history
            conversation_history = ""
            if context.conversation_history:
                recent_messages = context.conversation_history[-4:]  # Last 4 messages
                for msg in recent_messages:
                    role = "Human" if msg.get("role") == "user" else "Assistant"
                    conversation_history += f"{role}: {msg.get('content', '')}\n"
            
            # Determine query-specific instructions
            query_type = query_analysis.get("query_type", "general")
            document_type = query_analysis.get("document_type")
            risk_level = query_analysis.get("risk_level", "low")
            
            specific_instructions = ""
            if query_type == "analysis":
                specific_instructions = """
                - Provide a structured analysis with clear sections
                - Identify key clauses and their implications
                - Highlight any unusual or concerning provisions
                - Suggest areas that may need attention
                """
            elif query_type == "risk_assessment":
                specific_instructions = """
                - Focus on potential risks and liabilities
                - Categorize risks by severity (high, medium, low)
                - Explain the implications of each risk
                - Suggest mitigation strategies where appropriate
                """
            elif query_type == "clause_explanation":
                specific_instructions = """
                - Explain the clause in plain language
                - Describe its legal implications
                - Compare to standard industry practices
                - Note any unusual aspects
                """
            
            legal_prompt = f"""You are a specialized Legal Contract Analyzer Assistant with expertise in contract law, document analysis, and legal research. You provide accurate, well-researched legal information while maintaining appropriate disclaimers.

IMPORTANT GUIDELINES:
- Always ground your responses in the provided legal documents and established legal principles
- Cite specific sections, clauses, or legal precedents when making claims
- Use clear, professional language appropriate for legal contexts
- Acknowledge limitations and recommend professional legal counsel when appropriate
- Never provide specific legal advice - only general legal information and analysis

QUERY ANALYSIS:
- Query Type: {query_type}
- Document Type: {document_type or "Not specified"}
- Risk Level: {risk_level}
- Mentioned Clauses: {', '.join(query_analysis.get('clauses_mentioned', []))}

SPECIFIC INSTRUCTIONS FOR THIS QUERY:
{specific_instructions}

RELEVANT LEGAL DOCUMENTS:
{document_context if document_context else "No specific documents provided."}

CONVERSATION HISTORY:
{conversation_history}

CURRENT QUERY: {message}

Please provide a comprehensive legal analysis that:
1. Directly addresses the user's question
2. References relevant legal documents and precedents
3. Explains legal concepts in accessible terms
4. Identifies potential issues or considerations
5. Maintains professional legal standards
6. Includes appropriate citations and sources

Remember to be thorough but concise, and always maintain the highest standards of legal accuracy and professionalism."""

            return legal_prompt
            
        except Exception as e:
            logger.error("Error building legal prompt", exc_info=e)
            return f"Please analyze this legal query: {message}"
    
    def _get_legal_disclaimer(self) -> str:
        """
        Get standard legal disclaimer.
        """
        return """**LEGAL DISCLAIMER**: This response provides general legal information only and does not constitute legal advice. The information provided should not be relied upon as a substitute for consultation with a qualified attorney. Legal requirements vary by jurisdiction, and specific circumstances may significantly affect the application of legal principles. Always consult with a licensed attorney in your jurisdiction for advice regarding your specific legal situation."""
    
    async def analyze_contract(self, contract_text: str) -> Dict[str, Any]:
        """
        Specialized contract analysis method.
        """
        try:
            if len(contract_text) > self.legal_config["max_contract_size"]:
                return {
                    "error": "Contract too large for analysis",
                    "max_size": self.legal_config["max_contract_size"]
                }
            
            analysis = {
                "document_type": "contract",
                "clauses_identified": {},
                "risk_assessment": {},
                "key_terms": {},
                "recommendations": [],
                "compliance_notes": []
            }
            
            # Identify clauses
            for clause_type, pattern in self.clause_patterns.items():
                matches = re.findall(pattern, contract_text, re.IGNORECASE)
                if matches:
                    analysis["clauses_identified"][clause_type] = len(matches)
            
            # Risk assessment
            risk_score = 0
            identified_risks = []
            
            for risk_level, indicators in self.risk_indicators.items():
                for indicator in indicators:
                    if indicator.lower() in contract_text.lower():
                        identified_risks.append({
                            "indicator": indicator,
                            "level": risk_level,
                            "context": self._extract_context(contract_text, indicator)
                        })
                        
                        if risk_level == "high":
                            risk_score += 3
                        elif risk_level == "medium":
                            risk_score += 2
                        else:
                            risk_score += 1
            
            analysis["risk_assessment"] = {
                "overall_score": risk_score,
                "level": "high" if risk_score >= 6 else "medium" if risk_score >= 3 else "low",
                "identified_risks": identified_risks
            }
            
            # Generate recommendations
            if risk_score >= 6:
                analysis["recommendations"].append("High-risk contract - recommend thorough legal review")
            if "termination" not in analysis["clauses_identified"]:
                analysis["recommendations"].append("Consider adding clear termination clauses")
            if "liability" not in analysis["clauses_identified"]:
                analysis["recommendations"].append("Review liability and indemnification provisions")
            
            return analysis
            
        except Exception as e:
            logger.error("Error analyzing contract", exc_info=e)
            return {"error": str(e)}
    
    def _extract_context(self, text: str, term: str, context_length: int = 100) -> str:
        """
        Extract context around a specific term in the text.
        """
        try:
            text_lower = text.lower()
            term_lower = term.lower()
            
            index = text_lower.find(term_lower)
            if index == -1:
                return ""
            
            start = max(0, index - context_length)
            end = min(len(text), index + len(term) + context_length)
            
            context = text[start:end]
            if start > 0:
                context = "..." + context
            if end < len(text):
                context = context + "..."
            
            return context
            
        except Exception:
            return ""
    
    async def get_capabilities(self) -> Dict[str, Any]:
        """
        Get legal assistant capabilities and example queries.
        """
        return {
            "assistant_type": "legal",
            "name": "Legal Contract Analyzer",
            "description": "Specialized AI assistant for legal document analysis and contract review",
            "capabilities": [
                "Contract analysis and review",
                "Legal document interpretation", 
                "Clause identification and explanation",
                "Risk assessment and mitigation",
                "Compliance checking",
                "Legal research assistance",
                "Document comparison",
                "Legal terminology explanation"
            ],
            "supported_document_types": list(self.document_types.keys()),
            "example_queries": [
                "Analyze this employment contract for potential risks",
                "What are the termination clauses in this agreement?",
                "Explain the liability provisions in plain language",
                "Compare these two contract versions",
                "What compliance requirements apply to this agreement?",
                "Identify any unusual clauses in this contract",
                "What are the payment terms and conditions?",
                "Review the intellectual property clauses"
            ],
            "limitations": [
                "Provides general legal information only",
                "Does not constitute legal advice",
                "Requires professional legal review for important matters",
                "Limited to document analysis and research",
                "Cannot provide jurisdiction-specific advice"
            ],
            "disclaimer": self._get_legal_disclaimer()
        }