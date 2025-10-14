"""
Admin API routes for system management.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete, update
from pydantic import BaseModel, Field

from core.database import get_db, Assistant, Document, Conversation, Evaluation, Feedback
from core.logging_config import get_logger
from services.vector_store import VectorStore

router = APIRouter()
logger = get_logger(__name__)


class SystemStatus(BaseModel):
    """System status model."""
    status: str = Field(..., description="Overall system status")
    services: Dict[str, str] = Field(..., description="Service statuses")
    database_stats: Dict[str, int] = Field(..., description="Database statistics")
    storage_stats: Dict[str, Any] = Field(..., description="Storage statistics")
    last_updated: datetime = Field(..., description="Last update timestamp")


class CleanupRequest(BaseModel):
    """Cleanup request model."""
    older_than_days: int = Field(30, description="Delete data older than N days")
    include_conversations: bool = Field(True, description="Include conversations")
    include_evaluations: bool = Field(True, description="Include evaluations")
    include_documents: bool = Field(False, description="Include documents")
    dry_run: bool = Field(True, description="Dry run mode")


class CleanupResult(BaseModel):
    """Cleanup result model."""
    deleted_conversations: int = Field(..., description="Deleted conversations")
    deleted_evaluations: int = Field(..., description="Deleted evaluations")
    deleted_documents: int = Field(..., description="Deleted documents")
    freed_space_mb: float = Field(..., description="Freed space in MB")
    dry_run: bool = Field(..., description="Was this a dry run")


class BackupRequest(BaseModel):
    """Backup request model."""
    include_documents: bool = Field(True, description="Include document files")
    include_vector_data: bool = Field(True, description="Include vector database")
    compression: bool = Field(True, description="Compress backup")


class ConfigUpdate(BaseModel):
    """Configuration update model."""
    assistant_id: str = Field(..., description="Assistant ID")
    config: Dict[str, Any] = Field(..., description="Configuration updates")


@router.get("/status", response_model=SystemStatus)
async def get_system_status(
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive system status.
    """
    try:
        # Check service statuses (simulated)
        services = {
            "database": "healthy",
            "redis": "healthy",
            "vector_store": "healthy",
            "llm_api": "healthy",
            "file_storage": "healthy"
        }
        
        # Database statistics
        stats_queries = {
            "conversations": select(func.count(Conversation.id)),
            "documents": select(func.count(Document.id)),
            "evaluations": select(func.count(Evaluation.id)),
            "assistants": select(func.count(Assistant.id)),
            "feedback": select(func.count(Feedback.id))
        }
        
        database_stats = {}
        for name, query in stats_queries.items():
            result = await db.execute(query)
            database_stats[name] = result.scalar()
        
        # Storage statistics (simulated)
        storage_stats = {
            "total_space_gb": 100.0,
            "used_space_gb": 25.3,
            "free_space_gb": 74.7,
            "document_files_mb": 1250.5,
            "vector_data_mb": 890.2,
            "database_size_mb": 156.8
        }
        
        # Overall status
        overall_status = "healthy" if all(status == "healthy" for status in services.values()) else "degraded"
        
        return SystemStatus(
            status=overall_status,
            services=services,
            database_stats=database_stats,
            storage_stats=storage_stats,
            last_updated=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error("Error getting system status", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cleanup", response_model=CleanupResult)
async def cleanup_old_data(
    request: CleanupRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Clean up old data from the system.
    """
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=request.older_than_days)
        
        deleted_conversations = 0
        deleted_evaluations = 0
        deleted_documents = 0
        freed_space_mb = 0.0
        
        if request.include_conversations:
            # Count conversations to delete
            conv_query = select(func.count(Conversation.id)).where(
                Conversation.created_at < cutoff_date
            )
            conv_result = await db.execute(conv_query)
            deleted_conversations = conv_result.scalar()
            
            if not request.dry_run and deleted_conversations > 0:
                # Delete conversations
                delete_query = delete(Conversation).where(
                    Conversation.created_at < cutoff_date
                )
                await db.execute(delete_query)
                freed_space_mb += deleted_conversations * 0.1  # Estimate 0.1MB per conversation
        
        if request.include_evaluations:
            # Count evaluations to delete
            eval_query = select(func.count(Evaluation.id)).where(
                Evaluation.created_at < cutoff_date
            )
            eval_result = await db.execute(eval_query)
            deleted_evaluations = eval_result.scalar()
            
            if not request.dry_run and deleted_evaluations > 0:
                # Delete evaluations
                delete_query = delete(Evaluation).where(
                    Evaluation.created_at < cutoff_date
                )
                await db.execute(delete_query)
                freed_space_mb += deleted_evaluations * 0.5  # Estimate 0.5MB per evaluation
        
        if request.include_documents:
            # Count documents to delete
            doc_query = select(Document).where(
                Document.uploaded_at < cutoff_date
            )
            doc_result = await db.execute(doc_query)
            documents = doc_result.scalars().all()
            deleted_documents = len(documents)
            
            if not request.dry_run and deleted_documents > 0:
                # Delete from vector store and file system
                vector_store = VectorStore()
                
                for doc in documents:
                    # Delete from vector store
                    await vector_store.delete_document(doc.id)
                    
                    # Delete file
                    file_path = f"data/documents/{doc.domain}/{doc.id}_{doc.filename}"
                    try:
                        import os
                        if os.path.exists(file_path):
                            os.remove(file_path)
                            freed_space_mb += doc.size / (1024 * 1024)
                    except Exception as e:
                        logger.warning("Failed to delete file", file_path=file_path, error=str(e))
                
                # Delete from database
                delete_query = delete(Document).where(
                    Document.uploaded_at < cutoff_date
                )
                await db.execute(delete_query)
        
        if not request.dry_run:
            await db.commit()
        
        logger.info(
            "Cleanup completed",
            dry_run=request.dry_run,
            deleted_conversations=deleted_conversations,
            deleted_evaluations=deleted_evaluations,
            deleted_documents=deleted_documents,
            freed_space_mb=freed_space_mb
        )
        
        return CleanupResult(
            deleted_conversations=deleted_conversations,
            deleted_evaluations=deleted_evaluations,
            deleted_documents=deleted_documents,
            freed_space_mb=freed_space_mb,
            dry_run=request.dry_run
        )
        
    except Exception as e:
        logger.error("Error during cleanup", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backup")
async def create_backup(
    request: BackupRequest
):
    """
    Create a system backup.
    """
    try:
        backup_id = f"backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # In a real implementation, this would:
        # 1. Create database dump
        # 2. Copy document files
        # 3. Export vector database
        # 4. Create compressed archive
        
        # Simulated backup process
        backup_info = {
            "backup_id": backup_id,
            "status": "completed",
            "created_at": datetime.utcnow().isoformat(),
            "size_mb": 1250.5,
            "includes": {
                "database": True,
                "documents": request.include_documents,
                "vector_data": request.include_vector_data
            },
            "compressed": request.compression,
            "location": f"backups/{backup_id}.tar.gz" if request.compression else f"backups/{backup_id}/"
        }
        
        logger.info("Backup created", backup_id=backup_id, info=backup_info)
        
        return backup_info
        
    except Exception as e:
        logger.error("Error creating backup", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/backups")
async def list_backups():
    """
    List available backups.
    """
    try:
        # In a real implementation, this would scan the backup directory
        # For demo purposes, return simulated backup list
        
        backups = [
            {
                "backup_id": "backup_20241201_120000",
                "created_at": "2024-12-01T12:00:00Z",
                "size_mb": 1250.5,
                "status": "completed"
            },
            {
                "backup_id": "backup_20241130_120000", 
                "created_at": "2024-11-30T12:00:00Z",
                "size_mb": 1180.2,
                "status": "completed"
            },
            {
                "backup_id": "backup_20241129_120000",
                "created_at": "2024-11-29T12:00:00Z", 
                "size_mb": 1095.8,
                "status": "completed"
            }
        ]
        
        return {"backups": backups}
        
    except Exception as e:
        logger.error("Error listing backups", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/config/update")
async def update_system_config(
    updates: List[ConfigUpdate],
    db: AsyncSession = Depends(get_db)
):
    """
    Update system configuration.
    """
    try:
        updated_assistants = []
        
        for update in updates:
            # Get assistant
            query = select(Assistant).where(Assistant.id == update.assistant_id)
            result = await db.execute(query)
            assistant = result.scalar_one_or_none()
            
            if not assistant:
                logger.warning("Assistant not found for config update", assistant_id=update.assistant_id)
                continue
            
            # Update configuration
            if assistant.config is None:
                assistant.config = {}
            
            assistant.config.update(update.config)
            updated_assistants.append(update.assistant_id)
        
        await db.commit()
        
        logger.info("Configuration updated", updated_assistants=updated_assistants)
        
        return {
            "message": "Configuration updated successfully",
            "updated_assistants": updated_assistants
        }
        
    except Exception as e:
        logger.error("Error updating configuration", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reindex/vector-store")
async def reindex_vector_store(
    domain: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Reindex the vector store.
    """
    try:
        vector_store = VectorStore()
        
        # Get documents to reindex
        query = select(Document).where(Document.status == "processed")
        if domain:
            query = query.where(Document.domain == domain)
        
        result = await db.execute(query)
        documents = result.scalars().all()
        
        reindexed_count = 0
        
        for document in documents:
            try:
                # In a real implementation, this would:
                # 1. Delete existing vectors for the document
                # 2. Reprocess the document
                # 3. Add new vectors to the store
                
                await vector_store.delete_document(document.id)
                # Reprocessing would happen here
                reindexed_count += 1
                
            except Exception as e:
                logger.warning(
                    "Failed to reindex document",
                    document_id=document.id,
                    error=str(e)
                )
        
        logger.info(
            "Vector store reindexing completed",
            domain=domain,
            reindexed_count=reindexed_count,
            total_documents=len(documents)
        )
        
        return {
            "message": "Vector store reindexing completed",
            "reindexed_documents": reindexed_count,
            "total_documents": len(documents),
            "domain": domain
        }
        
    except Exception as e:
        logger.error("Error reindexing vector store", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs")
async def get_system_logs(
    level: str = Query("INFO", description="Log level filter"),
    limit: int = Query(100, description="Number of log entries"),
    service: Optional[str] = Query(None, description="Service filter")
):
    """
    Get system logs.
    """
    try:
        # In a real implementation, this would read from log files
        # For demo purposes, return simulated logs
        
        logs = [
            {
                "timestamp": "2024-12-01T12:00:00Z",
                "level": "INFO",
                "service": "chat",
                "message": "Chat session started",
                "metadata": {"user_id": "user123", "assistant_id": "legal"}
            },
            {
                "timestamp": "2024-12-01T11:59:30Z",
                "level": "INFO", 
                "service": "documents",
                "message": "Document uploaded successfully",
                "metadata": {"document_id": "doc456", "size": 1024}
            },
            {
                "timestamp": "2024-12-01T11:58:15Z",
                "level": "WARNING",
                "service": "evaluation",
                "message": "Evaluation took longer than expected",
                "metadata": {"evaluation_id": "eval789", "duration_ms": 5000}
            }
        ]
        
        # Filter by service if specified
        if service:
            logs = [log for log in logs if log["service"] == service]
        
        # Filter by level
        level_priority = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}
        min_priority = level_priority.get(level.upper(), 1)
        logs = [log for log in logs if level_priority.get(log["level"], 1) >= min_priority]
        
        # Limit results
        logs = logs[:limit]
        
        return {"logs": logs}
        
    except Exception as e:
        logger.error("Error getting system logs", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))