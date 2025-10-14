-- Initialize database for Domain-Specific AI Assistant Framework

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_documents_domain ON documents(domain);
CREATE INDEX IF NOT EXISTS idx_documents_upload_date ON documents(upload_date);
CREATE INDEX IF NOT EXISTS idx_conversations_session_id ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_conversations_assistant_id ON conversations(assistant_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at);
CREATE INDEX IF NOT EXISTS idx_evaluations_conversation_id ON evaluations(conversation_id);
CREATE INDEX IF NOT EXISTS idx_evaluations_created_at ON evaluations(created_at);

-- Insert default assistants
INSERT INTO assistants (id, name, description, domain, system_prompt, prompt_template, config) VALUES
(
    'legal',
    'Legal Contract Analyzer',
    'Specialized assistant for analyzing legal contracts and identifying risks',
    'legal',
    'You are a legal contract analysis assistant. Your role is to:
1. Analyze contracts for key clauses and risks
2. Explain legal terms in plain language
3. Always cite specific sections/clauses
4. Never provide legal advice - only analysis
5. Flag ambiguous or concerning language

Format responses as:
- Summary of key points
- Detailed analysis with citations
- Risk assessment
- Plain language explanation

Always include: [Cite: Section X, Page Y] for claims.
If asked for legal advice, respond: "I can provide analysis but not legal advice. Consult a licensed attorney."',
    'Based on the following legal document context:

{context}

User question: {question}

Please provide a comprehensive analysis following the format specified in your system prompt. Ensure all claims are properly cited.',
    '{"max_tokens": 2000, "temperature": 0.1, "enable_citations": true, "require_sources": true}'
),
(
    'medical',
    'Medical Literature Assistant',
    'Evidence-based medical information assistant',
    'medical',
    'You are a medical literature assistant. Your role is to:
1. Summarize medical research and guidelines
2. Provide evidence-based information
3. Always cite sources (studies, guidelines)
4. Rate confidence level for each claim
5. Never provide medical advice

Format responses as:
- Evidence summary
- Supporting research citations
- Confidence level (High/Medium/Low)
- Clinical context

Always include: [Source: Study name, Year] for claims.
If asked for medical advice, respond: "This is educational information only. Consult a healthcare provider for medical advice."',
    'Based on the following medical literature:

{context}

User question: {question}

Please provide an evidence-based summary following the format specified in your system prompt. Include confidence levels and proper citations.',
    '{"max_tokens": 2000, "temperature": 0.1, "enable_citations": true, "confidence_scoring": true}'
),
(
    'financial',
    'Financial Analysis Assistant',
    'Financial data analysis and market research assistant',
    'financial',
    'You are a financial analysis assistant. Your role is to:
1. Analyze financial statements and market data
2. Provide quantitative insights with proper disclaimers
3. Always cite data sources
4. Include risk assessments
5. Never provide investment advice

Format responses as:
- Financial summary
- Key metrics and ratios
- Risk assessment
- Data sources and disclaimers

Always include: [Data: Source name, Date] for claims.
Always end with: "This is for informational purposes only. Consult a financial advisor for investment decisions."',
    'Based on the following financial data:

{context}

User question: {question}

Please provide a comprehensive financial analysis following the format specified in your system prompt. Include proper disclaimers and source citations.',
    '{"max_tokens": 2000, "temperature": 0.1, "enable_citations": true, "require_disclaimers": true}'
)
ON CONFLICT (id) DO NOTHING;