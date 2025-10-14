"""
Chat API routes for real-time conversation with AI assistants.
"""

import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from core.database import get_db, Conversation
from core.logging_config import get_logger
from services.chat_service import ChatService
from services.evaluation_service import EvaluationService

router = APIRouter()
logger = get_logger(__name__)


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str = Field(..., description="User message")
    assistant_id: str = Field(..., description="Assistant ID (legal, medical, financial)")
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    stream: bool = Field(True, description="Enable streaming response")


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str = Field(..., description="Assistant response")
    sources: list = Field(default=[], description="Source documents")
    confidence_score: Optional[float] = Field(None, description="Confidence score 0-1")
    hallucination_score: Optional[float] = Field(None, description="Hallucination risk score 0-1")
    session_id: str = Field(..., description="Session ID")
    response_time_ms: int = Field(..., description="Response time in milliseconds")


class ConversationHistory(BaseModel):
    """Conversation history model."""
    conversations: list[Dict[str, Any]] = Field(..., description="List of conversations")
    total_count: int = Field(..., description="Total conversation count")


@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Send a message to an AI assistant and get a response.
    
    This endpoint handles:
    - Message processing and validation
    - RAG retrieval and response generation
    - Hallucination detection
    - Response evaluation
    - Conversation logging
    """
    start_time = datetime.utcnow()
    
    try:
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        logger.info(
            "Processing chat request",
            assistant_id=request.assistant_id,
            session_id=session_id,
            message_length=len(request.message)
        )
        
        # Initialize chat service
        chat_service = ChatService()
        
        # Process the message
        result = await chat_service.process_message(
            message=request.message,
            assistant_id=request.assistant_id,
            session_id=session_id
        )
        
        # Calculate response time
        response_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        # Save conversation to database
        conversation = Conversation(
            session_id=uuid.UUID(session_id),
            assistant_id=request.assistant_id,
            user_message=request.message,
            assistant_response=result["response"],
            sources=result["sources"],
            confidence_score=result.get("confidence_score"),
            hallucination_score=result.get("hallucination_score"),
            response_time_ms=response_time_ms
        )
        
        db.add(conversation)
        await db.commit()
        
        # Schedule background evaluation
        background_tasks.add_task(
            evaluate_response_background,
            conversation.id,
            request.message,
            result["response"],
            result["sources"]
        )
        
        logger.info(
            "Chat request completed",
            session_id=session_id,
            response_time_ms=response_time_ms,
            confidence_score=result.get("confidence_score"),
            hallucination_score=result.get("hallucination_score")
        )
        
        return ChatResponse(
            response=result["response"],
            sources=result["sources"],
            confidence_score=result.get("confidence_score"),
            hallucination_score=result.get("hallucination_score"),
            session_id=session_id,
            response_time_ms=response_time_ms
        )
        
    except Exception as e:
        logger.error("Error processing chat request", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stream/{assistant_id}")
async def chat_stream(
    assistant_id: str,
    message: str,
    session_id: Optional[str] = None
):
    """
    Stream chat response for real-time UI updates.
    """
    try:
        session_id = session_id or str(uuid.uuid4())
        
        logger.info(
            "Starting chat stream",
            assistant_id=assistant_id,
            session_id=session_id
        )
        
        chat_service = ChatService()
        
        async def generate_stream():
            async for chunk in chat_service.stream_response(
                message=message,
                assistant_id=assistant_id,
                session_id=session_id
            ):
                yield f"data: {chunk}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
        
    except Exception as e:
        logger.error("Error in chat stream", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}", response_model=ConversationHistory)
async def get_conversation_history(
    session_id: str,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    Get conversation history for a session.
    """
    try:
        # Query conversations
        from sqlalchemy import select, func
        
        # Get conversations with pagination
        query = (
            select(Conversation)
            .where(Conversation.session_id == uuid.UUID(session_id))
            .order_by(Conversation.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        result = await db.execute(query)
        conversations = result.scalars().all()
        
        # Get total count
        count_query = select(func.count(Conversation.id)).where(
            Conversation.session_id == uuid.UUID(session_id)
        )
        count_result = await db.execute(count_query)
        total_count = count_result.scalar()
        
        # Format conversations
        formatted_conversations = [
            {
                "id": str(conv.id),
                "user_message": conv.user_message,
                "assistant_response": conv.assistant_response,
                "sources": conv.sources,
                "confidence_score": conv.confidence_score,
                "hallucination_score": conv.hallucination_score,
                "response_time_ms": conv.response_time_ms,
                "created_at": conv.created_at.isoformat(),
                "assistant_id": conv.assistant_id
            }
            for conv in conversations
        ]
        
        return ConversationHistory(
            conversations=formatted_conversations,
            total_count=total_count
        )
        
    except Exception as e:
        logger.error("Error getting conversation history", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations", response_model=List[Dict[str, Any]])
async def get_conversations(
    assistant_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all conversations, optionally filtered by assistant type.
    """
    try:
        from sqlalchemy import select, func, distinct
        
        # Build query
        query = select(Conversation)
        
        if assistant_type:
            query = query.where(Conversation.assistant_id == assistant_type)
        
        # Group by session_id to get unique conversations
        query = (
            query.order_by(Conversation.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        result = await db.execute(query)
        conversations = result.scalars().all()
        
        # Group conversations by session_id and get the latest message for each
        conversation_groups = {}
        for conv in conversations:
            session_id = str(conv.session_id)
            if session_id not in conversation_groups:
                conversation_groups[session_id] = {
                    "id": session_id,
                    "title": conv.user_message[:50] + "..." if len(conv.user_message) > 50 else conv.user_message,
                    "assistant_type": conv.assistant_id,
                    "last_message": conv.user_message,
                    "created_at": conv.created_at.isoformat(),
                    "updated_at": conv.created_at.isoformat(),
                    "message_count": 1
                }
            else:
                conversation_groups[session_id]["message_count"] += 1
                if conv.created_at > datetime.fromisoformat(conversation_groups[session_id]["updated_at"].replace('Z', '+00:00')):
                    conversation_groups[session_id]["updated_at"] = conv.created_at.isoformat()
                    conversation_groups[session_id]["last_message"] = conv.user_message
        
        # Convert to list and sort by updated_at
        conversation_list = list(conversation_groups.values())
        conversation_list.sort(key=lambda x: x["updated_at"], reverse=True)
        
        return conversation_list
        
    except Exception as e:
        logger.error("Error getting conversations", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


async def evaluate_response_background(
    conversation_id: uuid.UUID,
    question: str,
    response: str,
    sources: list
):
    """Background task to evaluate response quality."""
    try:
        evaluation_service = EvaluationService()
        await evaluation_service.evaluate_response(
            conversation_id=conversation_id,
            question=question,
            response=response,
            sources=sources
        )
        logger.info("Background evaluation completed", conversation_id=str(conversation_id))
    except Exception as e:
        logger.error("Error in background evaluation", exc_info=e, conversation_id=str(conversation_id))