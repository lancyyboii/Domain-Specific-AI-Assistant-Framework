"""
Assistant management API routes.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field

from core.database import get_db, Assistant
from core.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)


class AssistantResponse(BaseModel):
    """Assistant response model."""
    id: str = Field(..., description="Assistant ID")
    name: str = Field(..., description="Assistant name")
    description: Optional[str] = Field(None, description="Assistant description")
    domain: str = Field(..., description="Domain")
    is_active: bool = Field(..., description="Is active")
    config: Dict[str, Any] = Field(default={}, description="Configuration")


class AssistantConfig(BaseModel):
    """Assistant configuration model."""
    system_prompt: str = Field(..., description="System prompt")
    prompt_template: str = Field(..., description="Prompt template")
    config: Dict[str, Any] = Field(default={}, description="Additional configuration")


@router.get("/", response_model=List[AssistantResponse])
async def list_assistants(
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """
    List all available assistants.
    """
    try:
        query = select(Assistant)
        if active_only:
            query = query.where(Assistant.is_active == True)
        
        result = await db.execute(query)
        assistants = result.scalars().all()
        
        return [
            AssistantResponse(
                id=assistant.id,
                name=assistant.name,
                description=assistant.description,
                domain=assistant.domain,
                is_active=assistant.is_active,
                config=assistant.config
            )
            for assistant in assistants
        ]
        
    except Exception as e:
        logger.error("Error listing assistants", exc_info=e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{assistant_id}", response_model=AssistantResponse)
async def get_assistant(
    assistant_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific assistant details.
    """
    try:
        query = select(Assistant).where(Assistant.id == assistant_id)
        result = await db.execute(query)
        assistant = result.scalar_one_or_none()
        
        if not assistant:
            raise HTTPException(status_code=404, detail="Assistant not found")
        
        return AssistantResponse(
            id=assistant.id,
            name=assistant.name,
            description=assistant.description,
            domain=assistant.domain,
            is_active=assistant.is_active,
            config=assistant.config
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting assistant", exc_info=e, assistant_id=assistant_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{assistant_id}/config", response_model=AssistantConfig)
async def get_assistant_config(
    assistant_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get assistant configuration including prompts.
    """
    try:
        query = select(Assistant).where(Assistant.id == assistant_id)
        result = await db.execute(query)
        assistant = result.scalar_one_or_none()
        
        if not assistant:
            raise HTTPException(status_code=404, detail="Assistant not found")
        
        return AssistantConfig(
            system_prompt=assistant.system_prompt,
            prompt_template=assistant.prompt_template,
            config=assistant.config
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting assistant config", exc_info=e, assistant_id=assistant_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{assistant_id}/config")
async def update_assistant_config(
    assistant_id: str,
    config: AssistantConfig,
    db: AsyncSession = Depends(get_db)
):
    """
    Update assistant configuration.
    """
    try:
        query = select(Assistant).where(Assistant.id == assistant_id)
        result = await db.execute(query)
        assistant = result.scalar_one_or_none()
        
        if not assistant:
            raise HTTPException(status_code=404, detail="Assistant not found")
        
        # Update configuration
        assistant.system_prompt = config.system_prompt
        assistant.prompt_template = config.prompt_template
        assistant.config = config.config
        
        await db.commit()
        
        logger.info("Assistant configuration updated", assistant_id=assistant_id)
        
        return {"message": "Configuration updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error updating assistant config", exc_info=e, assistant_id=assistant_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{assistant_id}/capabilities")
async def get_assistant_capabilities(
    assistant_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get assistant capabilities and example queries.
    """
    try:
        # Define capabilities for each assistant
        capabilities = {
            "legal": {
                "name": "Legal Contract Analyzer",
                "capabilities": [
                    "Contract clause analysis",
                    "Risk identification in agreements", 
                    "Plain language explanations of legal terms",
                    "Comparison between contract versions"
                ],
                "example_queries": [
                    "What are the key termination clauses in this contract?",
                    "Identify potential risks in this agreement",
                    "Explain the liability section in simple terms",
                    "Compare the payment terms between these two contracts"
                ],
                "limitations": [
                    "Cannot provide legal advice",
                    "Analysis only, not recommendations",
                    "Consult licensed attorney for legal decisions"
                ]
            },
            "medical": {
                "name": "Medical Literature Assistant",
                "capabilities": [
                    "Literature search and summarization",
                    "Drug interaction checking",
                    "Clinical guideline recommendations", 
                    "Research paper analysis"
                ],
                "example_queries": [
                    "What are the latest treatments for diabetes?",
                    "Summarize recent research on COVID-19 vaccines",
                    "Check interactions between these medications",
                    "What do clinical guidelines say about hypertension?"
                ],
                "limitations": [
                    "Educational information only",
                    "Not medical advice",
                    "Consult healthcare provider for medical decisions"
                ]
            },
            "financial": {
                "name": "Financial Analysis Assistant", 
                "capabilities": [
                    "Financial statement analysis",
                    "Company research summaries",
                    "Investment risk assessment",
                    "Market trend interpretation"
                ],
                "example_queries": [
                    "Analyze Apple's latest quarterly earnings",
                    "What are the key financial ratios for this company?",
                    "Assess the investment risks of this stock",
                    "Explain the market trends in the tech sector"
                ],
                "limitations": [
                    "Informational purposes only",
                    "Not investment advice", 
                    "Consult financial advisor for investment decisions"
                ]
            }
        }
        
        if assistant_id not in capabilities:
            raise HTTPException(status_code=404, detail="Assistant not found")
        
        return capabilities[assistant_id]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting assistant capabilities", exc_info=e, assistant_id=assistant_id)
        raise HTTPException(status_code=500, detail=str(e))