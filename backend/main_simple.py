"""
Simplified FastAPI application for testing API endpoints.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Domain-Specific AI Assistant Framework",
    description="Production-ready framework for specialized AI assistants",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock data models
class AssistantResponse(BaseModel):
    id: str
    name: str
    description: str
    type: str
    status: str = "active"
    created_at: str
    updated_at: str

class ConversationResponse(BaseModel):
    id: str
    title: str
    assistant_type: str
    last_message: str
    created_at: str
    updated_at: str
    message_count: int

# Mock data
MOCK_ASSISTANTS = [
    {
        "id": "legal-assistant",
        "name": "Legal Assistant",
        "description": "Specialized in legal document analysis and compliance",
        "type": "legal",
        "status": "active",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    },
    {
        "id": "medical-assistant",
        "name": "Medical Assistant", 
        "description": "Expert in medical research and clinical guidelines",
        "type": "medical",
        "status": "active",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    },
    {
        "id": "financial-assistant",
        "name": "Financial Assistant",
        "description": "Specialized in financial analysis and market research",
        "type": "financial", 
        "status": "active",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
]

MOCK_CONVERSATIONS = [
    {
        "id": str(uuid.uuid4()),
        "title": "Legal contract review discussion",
        "assistant_type": "legal",
        "last_message": "Can you help me review this employment contract?",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "message_count": 5
    },
    {
        "id": str(uuid.uuid4()),
        "title": "Medical research query",
        "assistant_type": "medical",
        "last_message": "What are the latest treatments for diabetes?",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "message_count": 3
    }
]

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Global exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# Root endpoint
@app.get("/")
async def root():
    return {"message": "Domain-Specific AI Assistant Framework API", "status": "running"}

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

# Assistants endpoints
@app.get("/api/assistants", response_model=List[AssistantResponse])
async def list_assistants():
    """Get all available assistants."""
    try:
        return MOCK_ASSISTANTS
    except Exception as e:
        logger.error(f"Error listing assistants: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/assistants/{assistant_id}", response_model=AssistantResponse)
async def get_assistant(assistant_id: str):
    """Get specific assistant by ID."""
    try:
        assistant = next((a for a in MOCK_ASSISTANTS if a["id"] == assistant_id), None)
        if not assistant:
            raise HTTPException(status_code=404, detail="Assistant not found")
        return assistant
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting assistant: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Chat/Conversations endpoints
@app.get("/api/chat/conversations", response_model=List[ConversationResponse])
async def get_conversations(assistant_type: Optional[str] = None):
    """Get all conversations, optionally filtered by assistant type."""
    try:
        conversations = MOCK_CONVERSATIONS
        if assistant_type:
            conversations = [c for c in conversations if c["assistant_type"] == assistant_type]
        return conversations
    except Exception as e:
        logger.error(f"Error getting conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Admin endpoints
@app.get("/api/admin/settings")
async def get_system_settings():
    """Get system settings."""
    return {
        "max_tokens": 4000,
        "temperature": 0.7,
        "top_p": 0.9,
        "enable_hallucination_detection": True,
        "enable_evaluation": True,
        "log_level": "INFO"
    }

@app.put("/api/admin/settings")
async def update_system_settings(settings: dict):
    """Update system settings."""
    return {"message": "Settings updated successfully"}

@app.get("/api/admin/users")
async def get_users():
    """Get all users."""
    return [
        {
            "id": "user1",
            "username": "admin",
            "email": "admin@example.com",
            "role": "admin",
            "created_at": datetime.now().isoformat(),
            "last_login": datetime.now().isoformat()
        },
        {
            "id": "user2",
            "username": "user1",
            "email": "user1@example.com",
            "role": "user",
            "created_at": datetime.now().isoformat(),
            "last_login": datetime.now().isoformat()
        }
    ]

@app.get("/api/admin/analytics")
async def get_usage_analytics():
    """Get usage analytics."""
    return {
        "total_users": 2,
        "active_users": 1,
        "total_conversations": 5,
        "total_messages": 15,
        "usage_by_assistant": {
            "legal": 3,
            "medical": 2
        },
        "daily_usage": [
            {"date": "2024-01-01", "active_users": 1, "conversations": 2, "api_calls": 45},
            {"date": "2024-01-02", "active_users": 2, "conversations": 3, "api_calls": 67},
            {"date": "2024-01-03", "active_users": 3, "conversations": 5, "api_calls": 89},
            {"date": "2024-01-04", "active_users": 2, "conversations": 4, "api_calls": 56},
            {"date": "2024-01-05", "active_users": 4, "conversations": 6, "api_calls": 102}
        ]
    }

@app.get("/api/metrics/system")
async def get_system_metrics():
    """Get system metrics."""
    return {
        "total_conversations": 5,
        "total_messages": 15,
        "total_documents": 10,
        "total_evaluations": 3,
        "avg_response_time": 1.2,
        "avg_confidence": 0.85,
        "system_health": "healthy",
        "system_status": "healthy",
        "active_users": 12,
        "api_calls_today": 1250,
        "api_calls_rate": 15,
        "cpu_usage": 45,
        "memory_usage": 62,
        "disk_used": 85000000000,  # 85 GB in bytes
        "disk_total": 500000000000,  # 500 GB in bytes
        "services": {
            "database": "running",
            "redis": "running",
            "vector_store": "running",
            "llm_service": "running",
            "document_processor": "running"
        }
    }

@app.get("/api/admin/logs")
async def get_system_logs(level: Optional[str] = None, limit: Optional[int] = 100):
    """Get system logs."""
    return [
        {
            "timestamp": datetime.now().isoformat(),
            "level": "INFO",
            "message": "System started successfully",
            "module": "main"
        },
        {
            "timestamp": datetime.now().isoformat(),
            "level": "INFO",
            "message": "API endpoint called",
            "module": "api"
        }
    ]

# Evaluation endpoints
@app.get("/api/evaluation/evaluations")
async def get_evaluations(assistant_type: Optional[str] = None):
    """Get evaluations."""
    evaluations = [
        {
            "id": "eval1",
            "assistant_type": "legal",
            "test_case_count": 10,
            "avg_score": 0.85,
            "grade": "A",
            "status": "completed",
            "created_at": datetime.now().isoformat(),
            "completed_at": datetime.now().isoformat(),
            "metrics": {
                "faithfulness": 0.9,
                "answer_relevancy": 0.8,
                "context_precision": 0.85,
                "context_recall": 0.82,
                "hallucination_rate": 0.05,
                "response_quality": 0.88,
                "semantic_similarity": 0.87,
                "overall_score": 0.85,
                "grade": "A"
            },
            "details": []
        }
    ]
    if assistant_type:
        evaluations = [e for e in evaluations if e["assistant_type"] == assistant_type]
    return evaluations

@app.get("/api/evaluation/metrics")
async def get_evaluation_metrics():
    """Get evaluation metrics."""
    return {
        "total_evaluations": 3,
        "avg_score": 0.85,
        "pass_rate": 0.9,
        "by_assistant": {
            "legal": {"count": 2, "avg_score": 0.85, "pass_rate": 0.9},
            "medical": {"count": 1, "avg_score": 0.82, "pass_rate": 0.8}
        },
        "by_metric": {
            "faithfulness": {"avg_score": 0.9, "distribution": {"A": 2, "B": 1}},
            "answer_relevancy": {"avg_score": 0.8, "distribution": {"A": 1, "B": 2}}
        }
    }

@app.get("/api/evaluation/trends")
async def get_evaluation_trends():
    """Get evaluation trends."""
    return {
        "score_trend": [
            {"date": "2024-01-01", "avg_score": 0.8},
            {"date": "2024-01-02", "avg_score": 0.85}
        ],
        "volume_trend": [
            {"date": "2024-01-01", "count": 1},
            {"date": "2024-01-02", "count": 2}
        ],
        "assistant_trends": {
            "legal": [
                {"date": "2024-01-01", "avg_score": 0.85},
                {"date": "2024-01-02", "avg_score": 0.87}
            ]
        }
    }

@app.post("/api/evaluation/run")
async def run_evaluation(request: dict):
    """Run evaluation."""
    return {
        "id": "eval_new",
        "assistant_type": request.get("assistant_type", "legal"),
        "status": "running",
        "message": "Evaluation started"
    }

@app.post("/api/evaluation/ab-test")
async def run_ab_test(config: dict):
    """Run A/B test."""
    return {
        "test_id": "abtest1",
        "status": "completed",
        "results": {
            "assistant_a_score": 0.85,
            "assistant_b_score": 0.82,
            "winner": "assistant_a",
            "confidence": 0.95
        }
    }

# User settings endpoints
@app.get("/api/user/settings")
async def get_user_settings():
    """Get user settings."""
    return {
        "theme": "light",
        "language": "en",
        "notifications": True,
        "auto_save": True
    }

@app.put("/api/user/settings")
async def update_user_settings(settings: dict):
    """Update user settings."""
    return {"message": "User settings updated successfully"}

@app.post("/api/user/settings/reset")
async def reset_user_settings():
    """Reset user settings."""
    return {"message": "User settings reset to defaults"}

# Feedback endpoint
@app.post("/api/feedback")
async def submit_feedback(feedback: dict):
    """Submit feedback."""
    return {"message": "Feedback submitted successfully"}

# Documents endpoints
@app.get("/api/documents")
async def get_documents(assistant_type: Optional[str] = None):
    """Get documents."""
    return [
        {
            "id": "doc1",
            "filename": "legal_document.pdf",
            "title": "Legal Document",
            "content_type": "application/pdf",
            "file_size": 1024000,
            "upload_date": datetime.now().isoformat(),
            "processed": True,
            "chunk_count": 10,
            "metadata": {}
        }
    ]

@app.get("/api/documents/stats")
async def get_document_stats():
    """Get document statistics."""
    return {
        "total_documents": 10,
        "total_size": 10240000,
        "by_type": {"pdf": 5, "docx": 3, "txt": 2},
        "by_assistant": {"legal": 6, "medical": 4}
    }

@app.post("/api/documents/upload")
async def upload_document():
    """Upload document."""
    return {
        "id": "doc_new",
        "filename": "uploaded_document.pdf",
        "message": "Document uploaded successfully"
    }

@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete document."""
    return {"message": f"Document {document_id} deleted successfully"}

@app.post("/api/documents/{document_id}/reprocess")
async def reprocess_document(document_id: str):
    """Reprocess document."""
    return {
        "id": document_id,
        "message": "Document reprocessing started"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)