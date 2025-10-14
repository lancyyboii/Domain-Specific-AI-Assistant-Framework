"""
Document management API routes for knowledge base.
"""

import os
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, Field

from core.database import get_db, Document
from core.logging_config import get_logger
from services.document_processor import DocumentProcessor
from services.vector_store import VectorStore

router = APIRouter()
logger = get_logger(__name__)


class DocumentResponse(BaseModel):
    """Document response model."""
    id: str = Field(..., description="Document ID")
    filename: str = Field(..., description="Original filename")
    title: Optional[str] = Field(None, description="Document title")
    content_type: str = Field(..., description="Content type")
    size: int = Field(..., description="File size in bytes")
    domain: str = Field(..., description="Domain")
    status: str = Field(..., description="Processing status")
    chunk_count: int = Field(..., description="Number of chunks")
    metadata: Dict[str, Any] = Field(default={}, description="Document metadata")
    uploaded_at: datetime = Field(..., description="Upload timestamp")
    processed_at: Optional[datetime] = Field(None, description="Processing timestamp")


class DocumentUploadResponse(BaseModel):
    """Document upload response."""
    document_id: str = Field(..., description="Document ID")
    message: str = Field(..., description="Status message")
    status: str = Field(..., description="Processing status")


class DocumentStats(BaseModel):
    """Document statistics."""
    total_documents: int = Field(..., description="Total documents")
    by_domain: Dict[str, int] = Field(..., description="Documents by domain")
    by_status: Dict[str, int] = Field(..., description="Documents by status")
    total_chunks: int = Field(..., description="Total chunks")


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    domain: str = Form(...),
    title: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a document to the knowledge base.
    """
    try:
        # Validate file type
        allowed_types = {
            'application/pdf': '.pdf',
            'text/plain': '.txt',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
            'text/markdown': '.md'
        }
        
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {file.content_type}"
            )
        
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Read file content
        content = await file.read()
        
        # Create document record
        document = Document(
            id=document_id,
            filename=file.filename,
            title=title or file.filename,
            content_type=file.content_type,
            size=len(content),
            domain=domain,
            status="uploaded",
            metadata={"original_filename": file.filename}
        )
        
        db.add(document)
        await db.commit()
        
        # Save file to disk
        upload_dir = f"data/documents/{domain}"
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join(upload_dir, f"{document_id}_{file.filename}")
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Process document asynchronously
        processor = DocumentProcessor()
        vector_store = VectorStore()
        
        try:
            # Extract text and create chunks
            chunks = await processor.process_document(file_path, document_id, domain)
            
            # Store in vector database
            await vector_store.add_chunks(chunks, domain)
            
            # Update document status
            document.status = "processed"
            document.chunk_count = len(chunks)
            document.processed_at = datetime.utcnow()
            
            await db.commit()
            
            logger.info(
                "Document processed successfully",
                document_id=document_id,
                filename=file.filename,
                chunks=len(chunks)
            )
            
            return DocumentUploadResponse(
                document_id=document_id,
                message="Document uploaded and processed successfully",
                status="processed"
            )
            
        except Exception as e:
            # Update status to failed
            document.status = "failed"
            document.metadata["error"] = str(e)
            await db.commit()
            
            logger.error(
                "Document processing failed",
                exc_info=e,
                document_id=document_id,
                filename=file.filename
            )
            
            return DocumentUploadResponse(
                document_id=document_id,
                message=f"Document uploaded but processing failed: {str(e)}",
                status="failed"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error uploading document", exc_info=e, filename=file.filename)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    domain: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    List documents in the knowledge base.
    """
    try:
        query = select(Document)
        
        if domain:
            query = query.where(Document.domain == domain)
        
        if status:
            query = query.where(Document.status == status)
        
        query = query.offset(offset).limit(limit).order_by(Document.uploaded_at.desc())
        
        result = await db.execute(query)
        documents = result.scalars().all()
        
        return [
            DocumentResponse(
                id=doc.id,
                filename=doc.filename,
                title=doc.title,
                content_type=doc.content_type,
                size=doc.size,
                domain=doc.domain,
                status=doc.status,
                chunk_count=doc.chunk_count,
                metadata=doc.metadata,
                uploaded_at=doc.uploaded_at,
                processed_at=doc.processed_at
            )
            for doc in documents
        ]
        
    except Exception as e:
        logger.error("Error listing documents", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific document details.
    """
    try:
        query = select(Document).where(Document.id == document_id)
        result = await db.execute(query)
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return DocumentResponse(
            id=document.id,
            filename=document.filename,
            title=document.title,
            content_type=document.content_type,
            size=document.size,
            domain=document.domain,
            status=document.status,
            chunk_count=document.chunk_count,
            metadata=document.metadata,
            uploaded_at=document.uploaded_at,
            processed_at=document.processed_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting document", exc_info=e, document_id=document_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a document from the knowledge base.
    """
    try:
        query = select(Document).where(Document.id == document_id)
        result = await db.execute(query)
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete from vector store
        vector_store = VectorStore()
        await vector_store.delete_document(document_id)
        
        # Delete file from disk
        file_path = f"data/documents/{document.domain}/{document_id}_{document.filename}"
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Delete from database
        await db.delete(document)
        await db.commit()
        
        logger.info("Document deleted", document_id=document_id)
        
        return {"message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error deleting document", exc_info=e, document_id=document_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/overview", response_model=DocumentStats)
async def get_document_stats(
    db: AsyncSession = Depends(get_db)
):
    """
    Get document statistics.
    """
    try:
        # Total documents
        total_query = select(func.count(Document.id))
        total_result = await db.execute(total_query)
        total_documents = total_result.scalar()
        
        # Documents by domain
        domain_query = select(Document.domain, func.count(Document.id)).group_by(Document.domain)
        domain_result = await db.execute(domain_query)
        by_domain = {row[0]: row[1] for row in domain_result.fetchall()}
        
        # Documents by status
        status_query = select(Document.status, func.count(Document.id)).group_by(Document.status)
        status_result = await db.execute(status_query)
        by_status = {row[0]: row[1] for row in status_result.fetchall()}
        
        # Total chunks
        chunks_query = select(func.sum(Document.chunk_count))
        chunks_result = await db.execute(chunks_query)
        total_chunks = chunks_result.scalar() or 0
        
        return DocumentStats(
            total_documents=total_documents,
            by_domain=by_domain,
            by_status=by_status,
            total_chunks=total_chunks
        )
        
    except Exception as e:
        logger.error("Error getting document stats", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Reprocess a document (useful if processing failed).
    """
    try:
        query = select(Document).where(Document.id == document_id)
        result = await db.execute(query)
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Check if file exists
        file_path = f"data/documents/{document.domain}/{document_id}_{document.filename}"
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Document file not found")
        
        # Update status
        document.status = "processing"
        await db.commit()
        
        # Process document
        processor = DocumentProcessor()
        vector_store = VectorStore()
        
        try:
            # Remove existing chunks from vector store
            await vector_store.delete_document(document_id)
            
            # Extract text and create chunks
            chunks = await processor.process_document(file_path, document_id, document.domain)
            
            # Store in vector database
            await vector_store.add_chunks(chunks, document.domain)
            
            # Update document status
            document.status = "processed"
            document.chunk_count = len(chunks)
            document.processed_at = datetime.utcnow()
            
            await db.commit()
            
            logger.info("Document reprocessed successfully", document_id=document_id)
            
            return {"message": "Document reprocessed successfully"}
            
        except Exception as e:
            document.status = "failed"
            document.metadata["error"] = str(e)
            await db.commit()
            
            logger.error("Document reprocessing failed", exc_info=e, document_id=document_id)
            raise HTTPException(status_code=500, detail=f"Reprocessing failed: {str(e)}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error reprocessing document", exc_info=e, document_id=document_id)
        raise HTTPException(status_code=500, detail=str(e))