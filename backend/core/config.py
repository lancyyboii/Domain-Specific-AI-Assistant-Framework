"""
Configuration settings for the AI Assistant Framework.
"""

from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # API Keys
    OPENAI_API_KEY: str = Field(..., description="OpenAI API key")
    ANTHROPIC_API_KEY: Optional[str] = Field(None, description="Anthropic API key")
    PINECONE_API_KEY: str = Field(..., description="Pinecone API key")
    PINECONE_ENVIRONMENT: str = Field(..., description="Pinecone environment")
    
    # Database
    DATABASE_URL: str = Field(..., description="PostgreSQL database URL")
    REDIS_URL: str = Field(..., description="Redis URL")
    
    # Application
    ENVIRONMENT: str = Field("development", description="Environment")
    SECRET_KEY: str = Field("dev-secret-key", description="Secret key")
    CORS_ORIGINS: List[str] = Field(["http://localhost:3000"], description="CORS origins")
    
    # LLM Configuration
    DEFAULT_LLM_PROVIDER: str = Field("openai", description="Default LLM provider")
    DEFAULT_MODEL: str = Field("gpt-4", description="Default model")
    FALLBACK_MODEL: str = Field("gpt-3.5-turbo", description="Fallback model")
    MAX_TOKENS: int = Field(2000, description="Max tokens per response")
    TEMPERATURE: float = Field(0.1, description="LLM temperature")
    
    # RAG Configuration
    EMBEDDING_MODEL: str = Field("text-embedding-3-large", description="Embedding model")
    CHUNK_SIZE: int = Field(1000, description="Document chunk size")
    CHUNK_OVERLAP: int = Field(200, description="Chunk overlap")
    MAX_RETRIEVAL_DOCS: int = Field(20, description="Max documents to retrieve")
    RERANK_TOP_K: int = Field(5, description="Top K after re-ranking")
    
    # Evaluation
    ENABLE_HALLUCINATION_DETECTION: bool = Field(True, description="Enable hallucination detection")
    ENABLE_EVALUATION_LOGGING: bool = Field(True, description="Enable evaluation logging")
    BENCHMARK_MODE: bool = Field(False, description="Benchmark mode")
    
    # Performance
    MAX_CONCURRENT_REQUESTS: int = Field(50, description="Max concurrent requests")
    RESPONSE_TIMEOUT: int = Field(30, description="Response timeout in seconds")
    CACHE_TTL: int = Field(3600, description="Cache TTL in seconds")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()