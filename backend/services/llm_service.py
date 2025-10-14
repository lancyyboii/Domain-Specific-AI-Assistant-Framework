"""
LLM service for handling interactions with language models.
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, AsyncGenerator
from datetime import datetime
import openai
import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from core.config import get_settings
from core.logging_config import get_logger

settings = get_settings()
logger = get_logger(__name__)


class LLMService:
    """Service for interacting with language models."""
    
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.anthropic_client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 1000,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Generate response from LLM.
        """
        try:
            start_time = datetime.utcnow()
            
            if model.startswith("gpt"):
                response = await self._openai_generate(
                    messages, model, temperature, max_tokens, stream
                )
            elif model.startswith("claude"):
                response = await self._anthropic_generate(
                    messages, model, temperature, max_tokens, stream
                )
            else:
                raise ValueError(f"Unsupported model: {model}")
            
            end_time = datetime.utcnow()
            response_time = (end_time - start_time).total_seconds() * 1000
            
            logger.info(
                "LLM response generated",
                model=model,
                response_time_ms=response_time,
                tokens=response.get("usage", {}).get("total_tokens", 0)
            )
            
            return response
            
        except Exception as e:
            logger.error("Error generating LLM response", exc_info=e, model=model)
            raise
    
    async def _openai_generate(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
        stream: bool
    ) -> Dict[str, Any]:
        """Generate response using OpenAI API."""
        try:
            response = await self.openai_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                return {"stream": response}
            else:
                return {
                    "content": response.choices[0].message.content,
                    "model": response.model,
                    "usage": {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens
                    },
                    "finish_reason": response.choices[0].finish_reason
                }
                
        except Exception as e:
            logger.error("OpenAI API error", exc_info=e)
            raise
    
    async def _anthropic_generate(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
        stream: bool
    ) -> Dict[str, Any]:
        """Generate response using Anthropic API."""
        try:
            # Convert messages format for Anthropic
            system_message = ""
            anthropic_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    anthropic_messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            response = await self.anthropic_client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_message,
                messages=anthropic_messages,
                stream=stream
            )
            
            if stream:
                return {"stream": response}
            else:
                return {
                    "content": response.content[0].text,
                    "model": response.model,
                    "usage": {
                        "prompt_tokens": response.usage.input_tokens,
                        "completion_tokens": response.usage.output_tokens,
                        "total_tokens": response.usage.input_tokens + response.usage.output_tokens
                    },
                    "finish_reason": response.stop_reason
                }
                
        except Exception as e:
            logger.error("Anthropic API error", exc_info=e)
            raise
    
    async def stream_response(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> AsyncGenerator[str, None]:
        """
        Stream response from LLM.
        """
        try:
            response = await self.generate_response(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            
            if model.startswith("gpt"):
                async for chunk in response["stream"]:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            elif model.startswith("claude"):
                async for chunk in response["stream"]:
                    if chunk.type == "content_block_delta":
                        yield chunk.delta.text
                        
        except Exception as e:
            logger.error("Error streaming LLM response", exc_info=e)
            yield f"Error: {str(e)}"
    
    async def get_embeddings(
        self,
        texts: List[str],
        model: str = "text-embedding-ada-002"
    ) -> List[List[float]]:
        """
        Get embeddings for texts.
        """
        try:
            response = await self.openai_client.embeddings.create(
                model=model,
                input=texts
            )
            
            embeddings = [data.embedding for data in response.data]
            
            logger.info(
                "Embeddings generated",
                model=model,
                text_count=len(texts),
                embedding_dim=len(embeddings[0]) if embeddings else 0
            )
            
            return embeddings
            
        except Exception as e:
            logger.error("Error generating embeddings", exc_info=e)
            raise
    
    async def moderate_content(self, text: str) -> Dict[str, Any]:
        """
        Moderate content using OpenAI moderation API.
        """
        try:
            response = await self.openai_client.moderations.create(input=text)
            
            result = response.results[0]
            
            return {
                "flagged": result.flagged,
                "categories": result.categories.model_dump(),
                "category_scores": result.category_scores.model_dump()
            }
            
        except Exception as e:
            logger.error("Error moderating content", exc_info=e)
            return {"flagged": False, "categories": {}, "category_scores": {}}
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of text using LLM.
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": "Analyze the sentiment of the following text. Return a JSON object with 'sentiment' (positive/negative/neutral), 'confidence' (0-1), and 'reasoning'."
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
            
            response = await self.generate_response(
                messages=messages,
                model="gpt-3.5-turbo",
                temperature=0.1,
                max_tokens=200
            )
            
            # Parse JSON response
            try:
                result = json.loads(response["content"])
                return result
            except json.JSONDecodeError:
                return {
                    "sentiment": "neutral",
                    "confidence": 0.5,
                    "reasoning": "Could not parse sentiment analysis"
                }
                
        except Exception as e:
            logger.error("Error analyzing sentiment", exc_info=e)
            return {
                "sentiment": "neutral",
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}"
            }
    
    async def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """
        Extract keywords from text using LLM.
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": f"Extract the top {max_keywords} most important keywords from the following text. Return only a JSON array of keywords."
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
            
            response = await self.generate_response(
                messages=messages,
                model="gpt-3.5-turbo",
                temperature=0.1,
                max_tokens=200
            )
            
            # Parse JSON response
            try:
                keywords = json.loads(response["content"])
                return keywords if isinstance(keywords, list) else []
            except json.JSONDecodeError:
                return []
                
        except Exception as e:
            logger.error("Error extracting keywords", exc_info=e)
            return []
    
    async def summarize_text(
        self,
        text: str,
        max_length: int = 200,
        style: str = "concise"
    ) -> str:
        """
        Summarize text using LLM.
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": f"Summarize the following text in a {style} style, keeping it under {max_length} words."
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
            
            response = await self.generate_response(
                messages=messages,
                model="gpt-3.5-turbo",
                temperature=0.3,
                max_tokens=max_length * 2  # Rough token estimate
            )
            
            return response["content"]
            
        except Exception as e:
            logger.error("Error summarizing text", exc_info=e)
            return "Error generating summary"
    
    async def check_model_availability(self, model: str) -> bool:
        """
        Check if a model is available.
        """
        try:
            if model.startswith("gpt"):
                # Try a simple completion
                await self.openai_client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": "test"}],
                    max_tokens=1
                )
                return True
            elif model.startswith("claude"):
                # Try a simple completion
                await self.anthropic_client.messages.create(
                    model=model,
                    max_tokens=1,
                    messages=[{"role": "user", "content": "test"}]
                )
                return True
            else:
                return False
                
        except Exception as e:
            logger.warning("Model not available", model=model, error=str(e))
            return False
    
    async def get_available_models(self) -> Dict[str, List[str]]:
        """
        Get list of available models.
        """
        models = {
            "openai": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"],
            "anthropic": ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"]
        }
        
        # In a real implementation, you might check availability
        available_models = {"openai": [], "anthropic": []}
        
        for provider, model_list in models.items():
            for model in model_list:
                if await self.check_model_availability(model):
                    available_models[provider].append(model)
        
        return available_models