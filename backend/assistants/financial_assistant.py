"""
Financial Assistant for financial analysis and investment research.
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import asyncio

from ..core.base_classes import BaseAssistant, ConversationContext, ResponseMetadata
from ..services.llm_service import LLMService
from ..services.rag_service import RAGService
from ..services.hallucination_detector import HallucinationDetector
from ..core.config import settings


class FinancialAssistant(BaseAssistant):
    """
    Specialized assistant for financial analysis and investment research.
    
    Features:
    - Financial statement analysis
    - Investment research and valuation
    - Risk assessment and portfolio analysis
    - Market trend analysis
    - Regulatory compliance guidance
    - Economic indicator interpretation
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        rag_service: RAGService,
        hallucination_detector: HallucinationDetector
    ):
        super().__init__(
            assistant_id="financial_assistant",
            name="Financial Analysis Assistant",
            description="Specialized in financial analysis and investment research",
            llm_service=llm_service,
            rag_service=rag_service,
            hallucination_detector=hallucination_detector
        )
        
        # Financial-specific configurations
        self.financial_domains = [
            "equity_analysis", "fixed_income", "derivatives", "portfolio_management",
            "risk_management", "corporate_finance", "financial_planning",
            "regulatory_compliance", "market_analysis", "economic_research"
        ]
        
        self.analysis_frameworks = {
            "fundamental": ["dcf", "comparable_company", "precedent_transaction"],
            "technical": ["trend_analysis", "momentum", "support_resistance"],
            "quantitative": ["statistical_models", "factor_models", "risk_metrics"],
            "qualitative": ["management_quality", "competitive_position", "industry_dynamics"]
        }
        
        self.risk_categories = [
            "market_risk", "credit_risk", "liquidity_risk", "operational_risk",
            "regulatory_risk", "concentration_risk", "currency_risk", "interest_rate_risk"
        ]
        
        self.financial_disclaimer = (
            "⚠️ **FINANCIAL DISCLAIMER**: This information is for educational and research purposes only "
            "and should not be considered as investment advice, financial advice, or recommendations. "
            "Past performance does not guarantee future results. Always consult with qualified financial "
            "professionals before making investment decisions. Consider your risk tolerance and investment objectives."
        )
    
    async def process_query(
        self,
        query: str,
        context: ConversationContext,
        **kwargs
    ) -> Tuple[str, ResponseMetadata]:
        """Process financial queries with specialized financial analysis."""
        
        # Detect query type
        query_type = self._detect_financial_query_type(query)
        
        # Get relevant financial documents and data
        rag_results = await self.rag_service.search(
            query=query,
            domain="financial",
            top_k=10,
            include_metadata=True
        )
        
        # Analyze financial context
        financial_context = await self._analyze_financial_context(query, rag_results)
        
        # Generate specialized response based on query type
        if query_type == "company_analysis":
            response = await self._handle_company_analysis(query, financial_context)
        elif query_type == "market_analysis":
            response = await self._handle_market_analysis(query, financial_context)
        elif query_type == "portfolio_analysis":
            response = await self._handle_portfolio_analysis(query, financial_context)
        elif query_type == "risk_assessment":
            response = await self._handle_risk_assessment(query, financial_context)
        elif query_type == "valuation":
            response = await self._handle_valuation_analysis(query, financial_context)
        elif query_type == "regulatory":
            response = await self._handle_regulatory_query(query, financial_context)
        elif query_type == "economic_analysis":
            response = await self._handle_economic_analysis(query, financial_context)
        else:
            response = await self._handle_general_financial_query(query, financial_context)
        
        # Add financial disclaimer
        response = f"{response}\n\n{self.financial_disclaimer}"
        
        # Detect hallucinations with financial-specific checks
        hallucination_result = await self.hallucination_detector.detect_hallucination(
            response=response,
            context=financial_context.get("context", ""),
            query=query,
            domain="financial"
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
                "financial_domain": financial_context.get("domain"),
                "analysis_framework": financial_context.get("framework"),
                "risk_level": financial_context.get("risk_level"),
                "time_horizon": financial_context.get("time_horizon"),
                "data_quality": financial_context.get("data_quality")
            }
        )
        
        return response, metadata
    
    def _detect_financial_query_type(self, query: str) -> str:
        """Detect the type of financial query."""
        query_lower = query.lower()
        
        # Company analysis patterns
        company_patterns = [
            r"company analysis", r"financial statements", r"earnings", r"revenue",
            r"balance sheet", r"income statement", r"cash flow", r"financial performance"
        ]
        
        # Market analysis patterns
        market_patterns = [
            r"market analysis", r"market trend", r"sector analysis", r"industry analysis",
            r"market outlook", r"economic indicators", r"market conditions"
        ]
        
        # Portfolio analysis patterns
        portfolio_patterns = [
            r"portfolio", r"asset allocation", r"diversification", r"portfolio optimization",
            r"investment strategy", r"portfolio performance", r"rebalancing"
        ]
        
        # Risk assessment patterns
        risk_patterns = [
            r"risk assessment", r"risk analysis", r"risk management", r"volatility",
            r"var", r"value at risk", r"stress test", r"scenario analysis"
        ]
        
        # Valuation patterns
        valuation_patterns = [
            r"valuation", r"dcf", r"discounted cash flow", r"comparable", r"multiples",
            r"fair value", r"intrinsic value", r"price target"
        ]
        
        # Regulatory patterns
        regulatory_patterns = [
            r"regulation", r"compliance", r"sec", r"regulatory", r"filing",
            r"disclosure", r"governance", r"audit"
        ]
        
        # Economic analysis patterns
        economic_patterns = [
            r"economic", r"gdp", r"inflation", r"interest rate", r"monetary policy",
            r"fiscal policy", r"economic outlook", r"recession"
        ]
        
        if any(re.search(pattern, query_lower) for pattern in company_patterns):
            return "company_analysis"
        elif any(re.search(pattern, query_lower) for pattern in market_patterns):
            return "market_analysis"
        elif any(re.search(pattern, query_lower) for pattern in portfolio_patterns):
            return "portfolio_analysis"
        elif any(re.search(pattern, query_lower) for pattern in risk_patterns):
            return "risk_assessment"
        elif any(re.search(pattern, query_lower) for pattern in valuation_patterns):
            return "valuation"
        elif any(re.search(pattern, query_lower) for pattern in regulatory_patterns):
            return "regulatory"
        elif any(re.search(pattern, query_lower) for pattern in economic_patterns):
            return "economic_analysis"
        else:
            return "general_financial"
    
    async def _analyze_financial_context(self, query: str, rag_results: Dict) -> Dict[str, Any]:
        """Analyze financial context from RAG results."""
        
        context_text = "\n".join([
            chunk.get("content", "") for chunk in rag_results.get("chunks", [])
        ])
        
        # Determine financial domain
        domain = self._identify_financial_domain(query, context_text)
        
        # Identify analysis framework
        framework = self._identify_analysis_framework(query, context_text)
        
        # Assess risk level
        risk_level = self._assess_risk_level(context_text)
        
        # Determine time horizon
        time_horizon = self._determine_time_horizon(query)
        
        # Evaluate data quality
        data_quality = self._evaluate_data_quality(rag_results.get("chunks", []))
        
        return {
            "context": context_text,
            "domain": domain,
            "framework": framework,
            "risk_level": risk_level,
            "time_horizon": time_horizon,
            "data_quality": data_quality
        }
    
    def _identify_financial_domain(self, query: str, context: str) -> Optional[str]:
        """Identify the relevant financial domain."""
        combined_text = f"{query} {context}".lower()
        
        domain_keywords = {
            "equity_analysis": ["stock", "equity", "share", "dividend", "earnings"],
            "fixed_income": ["bond", "fixed income", "yield", "credit", "duration"],
            "derivatives": ["option", "future", "derivative", "swap", "hedge"],
            "portfolio_management": ["portfolio", "allocation", "diversification", "optimization"],
            "risk_management": ["risk", "volatility", "var", "stress", "scenario"],
            "corporate_finance": ["merger", "acquisition", "capital structure", "financing"],
            "financial_planning": ["retirement", "planning", "goal", "savings", "insurance"],
            "regulatory_compliance": ["regulation", "compliance", "sec", "filing", "disclosure"],
            "market_analysis": ["market", "sector", "industry", "trend", "outlook"],
            "economic_research": ["economic", "gdp", "inflation", "policy", "indicator"]
        }
        
        for domain, keywords in domain_keywords.items():
            if any(keyword in combined_text for keyword in keywords):
                return domain
        
        return None
    
    def _identify_analysis_framework(self, query: str, context: str) -> Optional[str]:
        """Identify the appropriate analysis framework."""
        combined_text = f"{query} {context}".lower()
        
        if any(term in combined_text for term in ["dcf", "cash flow", "valuation", "intrinsic"]):
            return "fundamental"
        elif any(term in combined_text for term in ["technical", "chart", "trend", "momentum"]):
            return "technical"
        elif any(term in combined_text for term in ["statistical", "quantitative", "model", "factor"]):
            return "quantitative"
        elif any(term in combined_text for term in ["management", "competitive", "qualitative"]):
            return "qualitative"
        else:
            return "fundamental"  # Default
    
    def _assess_risk_level(self, context: str) -> str:
        """Assess the risk level based on context."""
        context_lower = context.lower()
        
        high_risk_indicators = [
            "high risk", "volatile", "speculative", "emerging market", "startup",
            "cryptocurrency", "leverage", "derivatives"
        ]
        
        low_risk_indicators = [
            "low risk", "conservative", "stable", "blue chip", "government bond",
            "treasury", "dividend", "defensive"
        ]
        
        if any(indicator in context_lower for indicator in high_risk_indicators):
            return "HIGH"
        elif any(indicator in context_lower for indicator in low_risk_indicators):
            return "LOW"
        else:
            return "MEDIUM"
    
    def _determine_time_horizon(self, query: str) -> str:
        """Determine the investment time horizon from the query."""
        query_lower = query.lower()
        
        if any(term in query_lower for term in ["short term", "day trading", "quarterly"]):
            return "SHORT_TERM"
        elif any(term in query_lower for term in ["long term", "retirement", "decade"]):
            return "LONG_TERM"
        else:
            return "MEDIUM_TERM"
    
    def _evaluate_data_quality(self, chunks: List[Dict]) -> str:
        """Evaluate the quality of financial data."""
        if not chunks:
            return "LOW"
        
        quality_indicators = []
        
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            content = chunk.get("content", "").lower()
            
            # Check for recent data
            if "2023" in content or "2024" in content:
                quality_indicators.append("RECENT")
            
            # Check for authoritative sources
            if any(source in content for source in ["sec", "10-k", "10-q", "annual report"]):
                quality_indicators.append("AUTHORITATIVE")
            
            # Check for quantitative data
            if any(indicator in content for indicator in ["$", "%", "million", "billion"]):
                quality_indicators.append("QUANTITATIVE")
        
        if len(quality_indicators) >= 2:
            return "HIGH"
        elif len(quality_indicators) == 1:
            return "MEDIUM"
        else:
            return "LOW"
    
    async def _handle_company_analysis(self, query: str, financial_context: Dict) -> str:
        """Handle company analysis queries."""
        
        prompt = f"""
        You are a financial analyst specializing in company analysis and equity research.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide a comprehensive company analysis including:
        1. **Financial Performance**: Revenue, profitability, and growth trends
        2. **Financial Position**: Balance sheet strength and liquidity analysis
        3. **Cash Flow Analysis**: Operating, investing, and financing cash flows
        4. **Key Ratios**: Profitability, efficiency, and leverage ratios
        5. **Competitive Position**: Market share and competitive advantages
        6. **Investment Thesis**: Key strengths, risks, and outlook
        
        Use financial data and maintain analytical rigor.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1800,
            temperature=0.2
        )
        
        return response
    
    async def _handle_market_analysis(self, query: str, financial_context: Dict) -> str:
        """Handle market and sector analysis queries."""
        
        prompt = f"""
        You are a financial analyst specializing in market and sector analysis.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide a comprehensive market analysis including:
        1. **Market Overview**: Current market conditions and trends
        2. **Sector Analysis**: Industry dynamics and performance
        3. **Economic Factors**: Macroeconomic influences and indicators
        4. **Technical Analysis**: Price trends and momentum indicators
        5. **Risk Factors**: Market risks and potential catalysts
        6. **Investment Implications**: Strategic considerations for investors
        
        Focus on data-driven insights and market fundamentals.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1600,
            temperature=0.2
        )
        
        return response
    
    async def _handle_portfolio_analysis(self, query: str, financial_context: Dict) -> str:
        """Handle portfolio analysis and optimization queries."""
        
        prompt = f"""
        You are a portfolio manager specializing in asset allocation and portfolio optimization.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide a comprehensive portfolio analysis including:
        1. **Asset Allocation**: Current allocation and optimization opportunities
        2. **Diversification Analysis**: Risk reduction through diversification
        3. **Performance Attribution**: Sources of returns and risk
        4. **Risk Metrics**: Portfolio volatility, beta, and risk-adjusted returns
        5. **Rebalancing Strategy**: Recommendations for portfolio adjustments
        6. **Strategic Considerations**: Long-term investment strategy alignment
        
        Emphasize modern portfolio theory and risk management principles.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1600,
            temperature=0.2
        )
        
        return response
    
    async def _handle_risk_assessment(self, query: str, financial_context: Dict) -> str:
        """Handle risk assessment and management queries."""
        
        prompt = f"""
        You are a risk management specialist focusing on financial risk analysis.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide a comprehensive risk assessment including:
        1. **Risk Identification**: Types of risks and their sources
        2. **Risk Measurement**: Quantitative risk metrics and models
        3. **Risk Analysis**: Probability and impact assessment
        4. **Stress Testing**: Scenario analysis and sensitivity testing
        5. **Risk Mitigation**: Strategies to reduce or manage risks
        6. **Monitoring Framework**: Ongoing risk monitoring and reporting
        
        Use established risk management frameworks and quantitative methods.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.2
        )
        
        return response
    
    async def _handle_valuation_analysis(self, query: str, financial_context: Dict) -> str:
        """Handle valuation and pricing queries."""
        
        prompt = f"""
        You are a valuation specialist focusing on financial modeling and asset pricing.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide a comprehensive valuation analysis including:
        1. **Valuation Methods**: DCF, comparable company, and precedent transaction analysis
        2. **Key Assumptions**: Growth rates, discount rates, and terminal values
        3. **Sensitivity Analysis**: Impact of key variable changes on valuation
        4. **Comparable Analysis**: Peer group comparison and relative valuation
        5. **Fair Value Estimate**: Target price range and investment recommendation
        6. **Valuation Risks**: Key risks to the valuation thesis
        
        Apply rigorous financial modeling and valuation methodologies.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1600,
            temperature=0.2
        )
        
        return response
    
    async def _handle_regulatory_query(self, query: str, financial_context: Dict) -> str:
        """Handle regulatory and compliance queries."""
        
        prompt = f"""
        You are a financial compliance specialist focusing on regulatory requirements.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide comprehensive regulatory guidance including:
        1. **Regulatory Framework**: Applicable laws and regulations
        2. **Compliance Requirements**: Specific obligations and deadlines
        3. **Filing Requirements**: Necessary disclosures and reports
        4. **Best Practices**: Industry standards and recommendations
        5. **Risk Considerations**: Compliance risks and penalties
        6. **Implementation**: Practical steps for compliance
        
        Reference current regulations and authoritative sources.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1400,
            temperature=0.2
        )
        
        return response
    
    async def _handle_economic_analysis(self, query: str, financial_context: Dict) -> str:
        """Handle economic analysis and macroeconomic queries."""
        
        prompt = f"""
        You are an economist specializing in macroeconomic analysis and market implications.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide comprehensive economic analysis including:
        1. **Economic Overview**: Current economic conditions and trends
        2. **Key Indicators**: GDP, inflation, employment, and other metrics
        3. **Policy Analysis**: Monetary and fiscal policy implications
        4. **Market Impact**: Effects on financial markets and asset classes
        5. **Outlook**: Economic forecasts and scenario analysis
        6. **Investment Implications**: Strategic considerations for investors
        
        Use economic theory and empirical data to support analysis.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1600,
            temperature=0.2
        )
        
        return response
    
    async def _handle_general_financial_query(self, query: str, financial_context: Dict) -> str:
        """Handle general financial queries."""
        
        prompt = f"""
        You are a financial analyst providing comprehensive financial analysis and insights.
        
        Query: {query}
        
        Financial Context:
        {financial_context.get('context', '')[:3000]}
        
        Provide a thorough financial analysis including:
        1. **Financial Overview**: Address the core financial question
        2. **Data Analysis**: Analyze relevant financial data and metrics
        3. **Market Context**: Consider broader market and economic factors
        4. **Risk Assessment**: Identify and evaluate relevant risks
        5. **Strategic Insights**: Provide actionable financial insights
        6. **Recommendations**: Suggest next steps or considerations
        
        Maintain analytical rigor and financial accuracy.
        """
        
        response = await self.llm_service.generate_response(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.3
        )
        
        return response
    
    async def analyze_financial_statements(
        self,
        financial_data: str,
        analysis_type: str = "comprehensive"
    ) -> Dict[str, Any]:
        """Analyze financial statements for key insights."""
        
        prompt = f"""
        Analyze the following financial statement data and provide key insights:
        
        Financial Data: {financial_data[:4000]}
        
        Provide analysis including:
        1. Financial performance trends
        2. Key financial ratios
        3. Strengths and weaknesses
        4. Risk factors
        5. Investment implications
        
        Format as structured financial analysis.
        """
        
        try:
            analysis = await self.llm_service.generate_response(
                prompt=prompt,
                max_tokens=1200,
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
    
    def get_financial_capabilities(self) -> Dict[str, Any]:
        """Get financial assistant capabilities and example queries."""
        
        return {
            "capabilities": [
                "Financial statement analysis",
                "Investment research and valuation",
                "Risk assessment and portfolio analysis",
                "Market trend analysis",
                "Regulatory compliance guidance",
                "Economic indicator interpretation",
                "Corporate finance analysis",
                "Quantitative financial modeling"
            ],
            "domains": self.financial_domains,
            "analysis_frameworks": self.analysis_frameworks,
            "risk_categories": self.risk_categories,
            "example_queries": [
                "Analyze Apple's latest quarterly earnings and financial performance",
                "What are the key risks in the current technology sector?",
                "Perform a DCF valuation analysis for Tesla stock",
                "How should I diversify my investment portfolio for retirement?",
                "Analyze the impact of Federal Reserve interest rate changes on bond markets",
                "What are the SEC filing requirements for public companies?",
                "Compare the financial metrics of major banks in the current environment",
                "Assess the economic implications of recent inflation data"
            ],
            "safety_features": [
                "Financial disclaimer on all responses",
                "Risk level assessment",
                "Data quality evaluation",
                "Time horizon consideration",
                "Regulatory compliance awareness"
            ]
        }