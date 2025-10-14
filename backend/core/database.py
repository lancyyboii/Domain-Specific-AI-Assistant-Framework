"""
Database configuration and models.
"""

import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import (
    Column, String, Text, DateTime, Float, Integer, JSON, 
    ForeignKey, Boolean, create_engine
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

from core.config import settings

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    echo=settings.ENVIRONMENT == "development",
    pool_size=20,
    max_overflow=0
)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

# Base class for models
Base = declarative_base()


class Document(Base):
    """Document model for storing knowledge base documents."""
    
    __tablename__ = "documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain = Column(String(50), nullable=False, index=True)
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    metadata = Column(JSON, default={})
    embedding_id = Column(String(255), nullable=True)
    upload_date = Column(DateTime, default=datetime.utcnow)
    last_indexed = Column(DateTime, nullable=True)
    chunk_count = Column(Integer, default=0)
    
    # Relationships
    conversations = relationship("Conversation", back_populates="documents")


class Conversation(Base):
    """Conversation model for storing chat history."""
    
    __tablename__ = "conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    assistant_id = Column(String(50), nullable=False, index=True)
    user_message = Column(Text, nullable=False)
    assistant_response = Column(Text, nullable=False)
    sources = Column(JSON, default=[])
    confidence_score = Column(Float, nullable=True)
    hallucination_score = Column(Float, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Foreign keys
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    
    # Relationships
    documents = relationship("Document", back_populates="conversations")
    evaluations = relationship("Evaluation", back_populates="conversation")


class Evaluation(Base):
    """Evaluation model for storing response quality metrics."""
    
    __tablename__ = "evaluations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    faithfulness_score = Column(Float, nullable=True)
    relevancy_score = Column(Float, nullable=True)
    context_precision = Column(Float, nullable=True)
    context_recall = Column(Float, nullable=True)
    human_rating = Column(Integer, nullable=True)  # 1-5 stars
    evaluation_method = Column(String(50), nullable=False)  # "automated", "llm_judge", "human"
    evaluation_details = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="evaluations")


class Assistant(Base):
    """Assistant model for storing domain-specific configurations."""
    
    __tablename__ = "assistants"
    
    id = Column(String(50), primary_key=True)  # e.g., "legal", "medical", "financial"
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    domain = Column(String(50), nullable=False)
    system_prompt = Column(Text, nullable=False)
    prompt_template = Column(Text, nullable=False)
    config = Column(JSON, default={})
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Feedback(Base):
    """User feedback model."""
    
    __tablename__ = "feedback"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    rating = Column(Integer, nullable=False)  # 1 (thumbs down) or 5 (thumbs up)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


async def get_db() -> AsyncSession:
    """Get database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)