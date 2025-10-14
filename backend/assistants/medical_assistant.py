"""
Medical Assistant for medical literature analysis and clinical decision support.
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import asyncio

from ..core.base_classes import BaseAssistant, ConversationContext, ResponseMetadata
from ..services.llm_service import LLMService
from ..services.rag_service import RAGService
from ..services.hallucination_detector import HallucinationDetector
from ..core.config import settings


class MedicalAssistant(BaseAssistant):
    """
    Specialized assistant for medical literature analysis and clinical decision support.
    
    Features:
    - Medical literature search and analysis
    - Clinical guideline interpretation
    - Drug interaction checking
    - Symptom analysis
    - Evidence-based recommendations
    - Medical terminology explanation
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        rag_service: RAGService,
        hallucination_detector: HallucinationDetector
    ):
        super().__init__(
            assistant_id="medical_assistant",
            name="Medical Literature Assistant",
            description="Specialized in medical literature analysis and clinical decision support",
            llm_service=llm_service,
            rag_service=rag_service,
            hallucination_detector=hallucination_detector
        )
        
        # Medical-specific configurations
        self.medical_specialties = [
            "cardiology", "neurology", "oncology", "pediatrics", "psychiatry",
            "surgery", "emergency_medicine", "internal_medicine", "radiology",
            "pathology", "pharmacology", "infectious_diseases"
        ]
        
        self.evidence_levels = {
            "systematic_review": 1,
            "randomized_controlled_trial": 2,
            "cohort_study": 3,
            "case_control_study": 4,
            "case_series": 5,
            "expert_opinion": 6
        }
        
        self.medical_disclaimer = (
            "⚠️ **MEDICAL DISCLAIMER**: This information is for educational purposes only "
            "and should not replace professional medical advice, diagnosis, or treatment. "
            "Always consult with qualified healthcare professionals for medical decisions."
        )
    
    async def process_query(
        self,
        query: str,
        context: ConversationContext,
        **kwargs
    ) -> Tuple[str, ResponseMetadata]:
        """Process medical queries with specialized medical analysis."""
        
        # Detect query type
        query_type = self._detect_medical_query_type(query)
        
        # Get relevant medical literature
        rag_results = await self.rag_service.search(
            query=query,
            domain="medical",
            top_k=10,
            include_metadata=True
        )
        
        # Analyze medical context
        medical_context = await self._analyze_medical_context(query, rag_results)
        
        # Generate specialized response based on query type
        if query_type == "drug_interaction":
            response = await self._handle_drug_interaction_query(query, medical_context)
        elif query_type == "symptom_analysis":
            response = await self._handle_symptom_analysis(query, medical_context)
        elif query_type == "literature_review":
            response = await self._handle_literature_review(query, medical_context)
        elif query_type == "clinical_guideline":
            response = await self._handle_clinical_guideline_query(query, medical_context)
        elif query_type == "terminology":
            response = await self._handle_medical_terminology(query, medical_context)
        else:
            response = await self._handle_general_medical_query(query, medical_context)
        
        # Add medical disclaimer
        response = f"{response}\n\n{self.medical_disclaimer}"
        
        # Detect hallucinations with medical-specific checks
        hallucination_result = await self.hallucination_detector.detect_hallucination(
            response=response,
            context=medical_context.get("context", ""),
            query=query,
            domain="medical"
        )
        
        # Create metadata
        metadata = ResponseMetadata(
            confidence_score=hallucination_result.confidence_score,
            sources=rag_results.get("sources", []),
            processing_time=0.0,  # Will be calculated by caller
            model_used=self.llm_service.default_model,
            hallucination_score=hallucination_result.overall_score,
            domain_specific_data={
                "query_type": query_type,
                "evidence_level": medical_context.get("evidence_level"),
                "medical_specialty": medical_context.get("specialty"),
                "clinical_relevance": medical_context.get("clinical_relevance"),
                "safety_considerations": medical_context.get("safety_considerations")
            }
        )
        
        return response, metadata
    
    def _detect_medical_query_type(self, query: str) -> str:
        """Detect the type of medical query."""
        query_lower = query.lower()
        
        # Drug interaction patterns
        drug_patterns = [
            r"drug interaction", r"medication interaction", r"contraindication",
            r"side effect", r"adverse reaction", r"dosage", r"pharmacokinetics"
        ]
        
        # Symptom analysis patterns
        symptom_patterns = [
            r"symptom", r"diagnosis", r"differential diagnosis", r"presentation",
            r"clinical sign", r"manifestation"
        ]
        
        # Literature review patterns
        literature_patterns = [
            r"literature review", r"systematic review", r"meta-analysis",
            r"clinical trial", r"study", r"research", r"evidence"
        ]
        
        # Clinical guideline patterns
        guideline_patterns = [
            r"guideline", r"protocol", r"recommendation", r"best practice",
            r"standard of care", r"treatment algorithm"
        ]
        
        # Medical terminology patterns
        terminology_patterns = [
            r"what is", r"define", r"meaning of", r"explain", r"terminology"
        ]
        
        if any(re.search(pattern, query_lower) for pattern in drug_patterns):
            return "drug_interaction"
        elif any(re.search(pattern, query_lower) for pattern in symptom_patterns):
            return "symptom_analysis"
        elif any(re.search(pattern, query_lower) for pattern in literature_patterns):
            return "literature_review"
        elif any(re.search(pattern, query_lower) for pattern in guideline_patterns):
            return "clinical_guideline"
        elif any(re.search(pattern, query_lower) for pattern in terminology_patterns):
            return "terminology"
        else:
            return "general_medical"
    
    async def _analyze_medical_context(self, query: str, rag_results: Dict) -> Dict[str, Any]:
        """Analyze medical context from RAG results."""
        
        context_text = "\n".join([
            chunk.get("content", "") for chunk in rag_results.get("chunks", [])
        ])
        
        # Determine medical specialty
        specialty = self._identify_medical_specialty(query, context_text)
        
        # Assess evidence level
        evidence_level = self._assess_evidence_level(rag_results.get("chunks", []))
        
        # Evaluate clinical relevance
        clinical_relevance = await self._evaluate_clinical_relevance(query, context_text)
        
        # Identify safety considerations
        safety_considerations = self._identify_safety_considerations(context_text)
        
        return {
            "context": context_text,
            "specialty": specialty,
            "evidence_level": evidence_level,
            "clinical_relevance": clinical_relevance,
            "safety_considerations": safety_considerations
        }
    
    def _identify_medical_specialty(self, query: str, context: str) -> Optional[str]:
        """Identify the relevant medical specialty."""
        combined_text = f"{query} {context}".lower()
        
        specialty_keywords = {
            "cardiology": ["heart", "cardiac", "cardiovascular", "ecg", "echo"],
            "neurology": ["brain", "neurological", "seizure", "stroke", "dementia"],
            "oncology": ["cancer", "tumor", "chemotherapy", "radiation", "metastasis"],
            "pediatrics": ["child", "pediatric", "infant", "adolescent", "growth"],
            "psychiatry": ["mental", "psychiatric", "depression", "anxiety", "psychosis"],
            "surgery": ["surgical", "operation", "procedure", "incision", "suture"],
            "emergency_medicine": ["emergency", "trauma", "acute", "critical", "resuscitation"],
            "internal_medicine": ["internal", "systemic", "chronic", "management"],
            "radiology": ["imaging", "x-ray", "ct", "mri", "ultrasound"],
            "pathology": ["pathology", "biopsy", "histology", "cytology"],
            "pharmacology": ["drug", "medication", "pharmacology", "dosage"],
            "infectious_diseases": ["infection", "bacterial", "viral", "antibiotic"]
        }
        
        for specialty, keywords in specialty_keywords.items():
            if any(keyword in combined_text for keyword in keywords):
                return specialty
        
        return None
    
    def _assess_evidence_level(self, chunks: List[Dict]) -> int:
        """Assess the evidence level of the retrieved literature."""
        if not chunks:
            return 6  # Lowest evidence level
        
        evidence_scores = []
        
        for chunk in chunks:
            content = chunk.get("content", "").lower()
            metadata = chunk.get("metadata", {})
            
            # Check for study type indicators
            if any(term in content for term in ["systematic review", "meta-analysis"]):
                evidence_scores.append(1)
            elif any(term in content for term in ["randomized controlled trial", "rct"]):
                evidence_scores.append(2)
            elif any(term in content for term in ["cohort study", "prospective"]):
                evidence_scores.append(3)
            elif any(term in content for term in ["case-control", "retrospective"]):
                evidence_scores.append(4)
            elif any(term in content for term in ["case series", "case report"]):
                evidence_scores.append(5)
            else:
                evidence_scores.append(6)
        
        # Return the best (lowest) evidence level found
        return min(evidence_scores) if evidence_scores else 6
    
    async def _evaluate_clinical_relevance(self, query: str, context: str) -> str:
        """Evaluate the clinical relevance of the information."""
        
        prompt = f"""
        Evaluate the clinical relevance of the following medical information for the given query.
        
        Query: {query}
        
        Medical Context: {context[:2000]}...
        
        Rate the clinical relevance as:
        - HIGH: Directly applicable to patient care and clinical decision-making
        - MEDIUM: Relevant background information that may inform clinical practice
        - LOW: Academic or theoretical interest with limited direct clinical application
        
        Provide only the rating (HIGH/MEDIUM/LOW) and a brief justification.
        """
        
        try:
            response = await self.llm_service.generate_response(
                prompt=prompt,
                max_tokens=200,
                temperature=0.1
            )
            
            if "HIGH" in response.upper():
                return "HIGH"
            elif "MEDIUM" in response.upper():
                return "MEDIUM"
            else:
                return "LOW"
                
        except Exception:
            return "MEDIUM"  # Default fallback
    
    def _identify_safety_considerations(self, context: str) -> List[str]:
        """Identify safety considerations from the medical context."""
        safety_keywords = {
            "contraindications": ["contraindicated", "contraindication", "should not"],
            "warnings": ["warning", "caution", "risk", "danger"],
            "adverse_effects": ["adverse effect", "side effect", "complication"],
            "drug_interactions": ["interaction", "interferes with", "affects"],
            "dosage_concerns": ["overdose", "underdose", "toxic", "therapeutic range"],
            "monitoring": ["monitor", "follow-up", "surveillance", "tracking"]
        }
        
        identified_concerns = []
        context_lower = context.lower()
        
        for category, keywords in safety_keywords.items():
            if any(keyword in context_lower for keyword in keywords):
                identified_concerns.append(category)
        
        return identified_concerns
    
    async def _handle_drug_interaction_query(self, query: str, medical_context: Dict) -> str:
        """Handle drug interaction and pharmacology queries."""
        
        prompt = f"""
        You are a medical literature assistant specializing in pharmacology and drug interactions.
        
        Query: {query}
        
        Medical Literature Context:
        {medical_context.get('context', '')[:3000]}
        
        Provide a comprehensive analysis including:
        1. **Drug Interaction Analysis**: Identify potential interactions and mechanisms
        2. **Clinical Significance**: Rate the severity and clinical importance
        3. **Mechanism of Action**: Explain how the interaction occurs
        4. **Management Recommendations**: Suggest monitoring or alternative approaches
        5. **Evidence Quality**: Assess the strength of evidence supporting the interaction
        
        Use medical literature citations and maintain clinical accuracy.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.2
        )
        
        return response
    
    async def _handle_symptom_analysis(self, query: str, medical_context: Dict) -> str:
        """Handle symptom analysis and diagnostic queries."""
        
        prompt = f"""
        You are a medical literature assistant specializing in clinical diagnosis and symptom analysis.
        
        Query: {query}
        
        Medical Literature Context:
        {medical_context.get('context', '')[:3000]}
        
        Provide a systematic analysis including:
        1. **Symptom Overview**: Describe the clinical presentation
        2. **Differential Diagnosis**: List potential conditions with likelihood
        3. **Diagnostic Approach**: Suggest appropriate investigations
        4. **Red Flags**: Identify concerning features requiring urgent attention
        5. **Evidence-Based Insights**: Reference relevant clinical studies
        
        Emphasize evidence-based medicine and clinical guidelines.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.2
        )
        
        return response
    
    async def _handle_literature_review(self, query: str, medical_context: Dict) -> str:
        """Handle literature review and research analysis queries."""
        
        prompt = f"""
        You are a medical literature assistant specializing in research analysis and evidence synthesis.
        
        Query: {query}
        
        Medical Literature Context:
        {medical_context.get('context', '')[:3000]}
        
        Provide a comprehensive literature analysis including:
        1. **Research Summary**: Synthesize key findings from available studies
        2. **Evidence Quality**: Assess study designs and methodological rigor
        3. **Clinical Implications**: Translate research findings to clinical practice
        4. **Knowledge Gaps**: Identify areas needing further research
        5. **Recommendations**: Provide evidence-based clinical recommendations
        
        Focus on systematic reviews, RCTs, and high-quality observational studies.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1800,
            temperature=0.2
        )
        
        return response
    
    async def _handle_clinical_guideline_query(self, query: str, medical_context: Dict) -> str:
        """Handle clinical guideline and protocol queries."""
        
        prompt = f"""
        You are a medical literature assistant specializing in clinical guidelines and best practices.
        
        Query: {query}
        
        Medical Literature Context:
        {medical_context.get('context', '')[:3000]}
        
        Provide guideline-based recommendations including:
        1. **Current Guidelines**: Reference relevant professional society recommendations
        2. **Evidence Basis**: Explain the evidence supporting the guidelines
        3. **Implementation**: Practical steps for clinical application
        4. **Updates**: Note any recent changes or emerging recommendations
        5. **Quality Measures**: Suggest metrics for monitoring adherence
        
        Prioritize evidence-based guidelines from reputable medical organizations.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.2
        )
        
        return response
    
    async def _handle_medical_terminology(self, query: str, medical_context: Dict) -> str:
        """Handle medical terminology and concept explanation queries."""
        
        prompt = f"""
        You are a medical literature assistant specializing in medical education and terminology.
        
        Query: {query}
        
        Medical Literature Context:
        {medical_context.get('context', '')[:3000]}
        
        Provide a comprehensive explanation including:
        1. **Definition**: Clear, accurate definition of the medical term/concept
        2. **Clinical Context**: How it applies in clinical practice
        3. **Related Terms**: Associated terminology and concepts
        4. **Clinical Significance**: Why this concept is important in medicine
        5. **Examples**: Practical examples or case scenarios
        
        Make complex medical concepts accessible while maintaining accuracy.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1200,
            temperature=0.2
        )
        
        return response
    
    async def _handle_general_medical_query(self, query: str, medical_context: Dict) -> str:
        """Handle general medical queries."""
        
        prompt = f"""
        You are a medical literature assistant providing evidence-based medical information.
        
        Query: {query}
        
        Medical Literature Context:
        {medical_context.get('context', '')[:3000]}
        
        Provide a comprehensive response including:
        1. **Medical Overview**: Address the core medical question
        2. **Evidence-Based Information**: Reference relevant medical literature
        3. **Clinical Considerations**: Discuss practical clinical aspects
        4. **Safety Information**: Highlight important safety considerations
        5. **Further Resources**: Suggest additional reliable medical resources
        
        Maintain clinical accuracy and emphasize evidence-based medicine.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.3
        )
        
        return response
    
    async def analyze_medical_literature(
        self,
        literature_text: str,
        analysis_type: str = "comprehensive"
    ) -> Dict[str, Any]:
        """Analyze medical literature for key insights."""
        
        prompt = f"""
        Analyze the following medical literature and extract key information:
        
        Literature: {literature_text[:4000]}
        
        Provide analysis including:
        1. Study design and methodology
        2. Key findings and results
        3. Clinical significance
        4. Limitations and biases
        5. Implications for practice
        
        Format as structured analysis.
        """
        
        try:
            analysis = await self.llm_service.generate_response(
                prompt=prompt,
                max_tokens=1000,
                temperature=0.1
            )
            
            return {
                "analysis": analysis,
                "timestamp": datetime.now().isoformat(),
                "analysis_type": analysis_type
            }
            
        except Exception as e:
            return {
                "error": f"Analysis failed: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    def get_medical_capabilities(self) -> Dict[str, Any]:
        """Get medical assistant capabilities and example queries."""
        
        return {
            "capabilities": [
                "Medical literature search and analysis",
                "Clinical guideline interpretation",
                "Drug interaction checking",
                "Symptom analysis and differential diagnosis",
                "Evidence-based recommendations",
                "Medical terminology explanation",
                "Research methodology evaluation",
                "Clinical decision support"
            ],
            "specialties": self.medical_specialties,
            "evidence_levels": self.evidence_levels,
            "example_queries": [
                "What are the drug interactions between warfarin and antibiotics?",
                "Analyze the latest research on COVID-19 treatments",
                "Explain the differential diagnosis for chest pain in emergency medicine",
                "What are the current guidelines for hypertension management?",
                "Define acute coronary syndrome and its clinical presentation",
                "Review the evidence for statins in primary prevention",
                "What are the contraindications for MRI in patients with implants?",
                "Analyze the pharmacokinetics of beta-blockers in elderly patients"
            ],
            "safety_features": [
                "Medical disclaimer on all responses",
                "Evidence-level assessment",
                "Safety consideration identification",
                "Clinical relevance evaluation",
                "Hallucination detection for medical accuracy"
            ]
        }