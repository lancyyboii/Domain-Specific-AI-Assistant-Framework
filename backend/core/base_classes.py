"""
Base classes for the Domain-Specific AI Assistant Framework.
Provides plugin architecture and extensible components.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, AsyncGenerator
from datetime import datetime
from enum import Enum
import uuid

from core.logging_config import get_logger

logger = get_logger(__name__)


class AssistantType(Enum):
    """Supported assistant types."""
    LEGAL = "legal"
    MEDICAL = "medical"
    FINANCIAL = "financial"
    GENERIC = "generic"


class HallucinationLevel(Enum):
    """Hallucination detection levels."""
    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class EvaluationMetric(Enum):
    """Evaluation metrics."""
    FAITHFULNESS = "faithfulness"
    ANSWER_RELEVANCY = "answer_relevancy"
    CONTEXT_PRECISION = "context_precision"
    CONTEXT_RECALL = "context_recall"
    HALLUCINATION_RATE = "hallucination_rate"
    RESPONSE_TIME = "response_time"
    CITATION_ACCURACY = "citation_accuracy"


class BaseAssistant(ABC):
    """
    Base class for all domain-specific assistants.
    """
    
    def __init__(self, assistant_id: str, config: Dict[str, Any]):
        self.assistant_id = assistant_id
        self.config = config
        self.assistant_type = AssistantType(config.get("type", "generic"))
        self.system_prompt = config.get("system_prompt", "")
        self.prompt_template = config.get("prompt_template", "")
        self.capabilities = config.get("capabilities", [])
        self.created_at = datetime.utcnow()
        
    @abstractmethod
    async def process_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Process a user query and return a response.
        
        Args:
            query: User's question or request
            context: Additional context for the query
            conversation_history: Previous conversation messages
            
        Returns:
            Dict containing response, sources, confidence, etc.
        """
        pass
    
    @abstractmethod
    async def validate_query(self, query: str) -> Dict[str, Any]:
        """
        Validate if the query is appropriate for this assistant.
        
        Args:
            query: User's question or request
            
        Returns:
            Dict with validation result and feedback
        """
        pass
    
    @abstractmethod
    async def get_example_queries(self) -> List[str]:
        """
        Get example queries that this assistant can handle.
        
        Returns:
            List of example query strings
        """
        pass
    
    async def get_capabilities(self) -> List[str]:
        """Get assistant capabilities."""
        return self.capabilities
    
    async def update_config(self, new_config: Dict[str, Any]):
        """Update assistant configuration."""
        self.config.update(new_config)
        self.system_prompt = self.config.get("system_prompt", self.system_prompt)
        self.prompt_template = self.config.get("prompt_template", self.prompt_template)
        self.capabilities = self.config.get("capabilities", self.capabilities)
        
        logger.info(
            "Assistant configuration updated",
            assistant_id=self.assistant_id,
            assistant_type=self.assistant_type.value
        )


class BaseRetriever(ABC):
    """
    Base class for document retrievers.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.retriever_type = config.get("type", "base")
        
    @abstractmethod
    async def retrieve(
        self,
        query: str,
        domain: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: Search query
            domain: Domain to search in
            top_k: Number of results to return
            filters: Additional filters to apply
            
        Returns:
            List of relevant documents with metadata
        """
        pass
    
    @abstractmethod
    async def add_documents(
        self,
        documents: List[Dict[str, Any]],
        domain: str
    ):
        """
        Add documents to the retriever.
        
        Args:
            documents: List of documents to add
            domain: Domain to add documents to
        """
        pass
    
    @abstractmethod
    async def delete_document(self, document_id: str, domain: str):
        """
        Delete a document from the retriever.
        
        Args:
            document_id: ID of document to delete
            domain: Domain the document belongs to
        """
        pass
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get retriever statistics."""
        return {"type": self.retriever_type, "config": self.config}


class BaseEvaluator(ABC):
    """
    Base class for evaluation components.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.evaluator_type = config.get("type", "base")
        self.metrics = config.get("metrics", [])
        
    @abstractmethod
    async def evaluate_response(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]],
        ground_truth: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate a response against various metrics.
        
        Args:
            query: Original query
            response: Generated response
            context: Retrieved context documents
            ground_truth: Expected answer (if available)
            
        Returns:
            Dict with evaluation scores and details
        """
        pass
    
    @abstractmethod
    async def evaluate_retrieval(
        self,
        query: str,
        retrieved_docs: List[Dict[str, Any]],
        relevant_docs: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Evaluate retrieval quality.
        
        Args:
            query: Search query
            retrieved_docs: Documents retrieved by the system
            relevant_docs: Known relevant document IDs (if available)
            
        Returns:
            Dict with retrieval evaluation scores
        """
        pass
    
    async def get_supported_metrics(self) -> List[str]:
        """Get list of supported evaluation metrics."""
        return self.metrics


class BaseHallucinationDetector(ABC):
    """
    Base class for hallucination detection components.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.detector_type = config.get("type", "base")
        self.detection_levels = config.get("levels", [level.value for level in HallucinationLevel])
        
    @abstractmethod
    async def detect_hallucination(
        self,
        query: str,
        response: str,
        context: List[Dict[str, Any]],
        citations: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Detect potential hallucinations in a response.
        
        Args:
            query: Original query
            response: Generated response
            context: Source documents used
            citations: Citation information
            
        Returns:
            Dict with hallucination detection results
        """
        pass
    
    @abstractmethod
    async def verify_citations(
        self,
        response: str,
        citations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Verify that citations support the claims in the response.
        
        Args:
            response: Generated response with claims
            citations: Citation information
            
        Returns:
            Dict with citation verification results
        """
        pass
    
    async def get_detection_levels(self) -> List[int]:
        """Get supported detection levels."""
        return self.detection_levels


class BaseDocumentProcessor(ABC):
    """
    Base class for document processing components.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.processor_type = config.get("type", "base")
        self.supported_formats = config.get("formats", [])
        
    @abstractmethod
    async def process_document(
        self,
        document_path: str,
        document_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a document and extract content.
        
        Args:
            document_path: Path to the document
            document_type: Type of document (pdf, docx, etc.)
            metadata: Additional metadata
            
        Returns:
            Dict with processed content and metadata
        """
        pass
    
    @abstractmethod
    async def extract_metadata(
        self,
        document_path: str,
        document_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract metadata from a document.
        
        Args:
            document_path: Path to the document
            document_type: Type of document
            
        Returns:
            Dict with extracted metadata
        """
        pass
    
    async def get_supported_formats(self) -> List[str]:
        """Get list of supported document formats."""
        return self.supported_formats


class BasePlugin(ABC):
    """
    Base class for framework plugins.
    """
    
    def __init__(self, plugin_id: str, config: Dict[str, Any]):
        self.plugin_id = plugin_id
        self.config = config
        self.plugin_type = config.get("type", "base")
        self.version = config.get("version", "1.0.0")
        self.enabled = config.get("enabled", True)
        
    @abstractmethod
    async def initialize(self):
        """Initialize the plugin."""
        pass
    
    @abstractmethod
    async def cleanup(self):
        """Cleanup plugin resources."""
        pass
    
    @abstractmethod
    async def get_capabilities(self) -> Dict[str, Any]:
        """Get plugin capabilities and metadata."""
        pass
    
    async def enable(self):
        """Enable the plugin."""
        self.enabled = True
        await self.initialize()
        
    async def disable(self):
        """Disable the plugin."""
        self.enabled = False
        await self.cleanup()


class ConversationContext:
    """
    Context object for managing conversation state.
    """
    
    def __init__(self, conversation_id: Optional[str] = None):
        self.conversation_id = conversation_id or str(uuid.uuid4())
        self.messages: List[Dict[str, Any]] = []
        self.metadata: Dict[str, Any] = {}
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Add a message to the conversation."""
        message = {
            "id": str(uuid.uuid4()),
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow().isoformat()
        }
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
        
    def get_recent_messages(self, count: int = 10) -> List[Dict[str, Any]]:
        """Get recent messages from the conversation."""
        return self.messages[-count:] if self.messages else []
        
    def get_context_summary(self) -> str:
        """Get a summary of the conversation context."""
        if not self.messages:
            return ""
            
        recent_messages = self.get_recent_messages(5)
        summary_parts = []
        
        for msg in recent_messages:
            role = msg["role"]
            content = msg["content"][:200] + "..." if len(msg["content"]) > 200 else msg["content"]
            summary_parts.append(f"{role}: {content}")
            
        return "\n".join(summary_parts)


class ResponseMetadata:
    """
    Metadata for assistant responses.
    """
    
    def __init__(self):
        self.response_id = str(uuid.uuid4())
        self.timestamp = datetime.utcnow()
        self.processing_time: Optional[float] = None
        self.token_count: Optional[int] = None
        self.confidence_score: Optional[float] = None
        self.hallucination_score: Optional[float] = None
        self.sources: List[Dict[str, Any]] = []
        self.citations: List[Dict[str, Any]] = []
        self.evaluation_scores: Dict[str, float] = {}
        self.warnings: List[str] = []
        self.errors: List[str] = []
        
    def add_source(self, source: Dict[str, Any]):
        """Add a source document."""
        self.sources.append(source)
        
    def add_citation(self, citation: Dict[str, Any]):
        """Add a citation."""
        self.citations.append(citation)
        
    def add_evaluation_score(self, metric: str, score: float):
        """Add an evaluation score."""
        self.evaluation_scores[metric] = score
        
    def add_warning(self, warning: str):
        """Add a warning message."""
        self.warnings.append(warning)
        
    def add_error(self, error: str):
        """Add an error message."""
        self.errors.append(error)
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "response_id": self.response_id,
            "timestamp": self.timestamp.isoformat(),
            "processing_time": self.processing_time,
            "token_count": self.token_count,
            "confidence_score": self.confidence_score,
            "hallucination_score": self.hallucination_score,
            "sources": self.sources,
            "citations": self.citations,
            "evaluation_scores": self.evaluation_scores,
            "warnings": self.warnings,
            "errors": self.errors
        }


class PluginRegistry:
    """
    Registry for managing framework plugins.
    """
    
    def __init__(self):
        self.plugins: Dict[str, BasePlugin] = {}
        self.plugin_types: Dict[str, List[str]] = {}
        
    async def register_plugin(self, plugin: BasePlugin):
        """Register a new plugin."""
        try:
            self.plugins[plugin.plugin_id] = plugin
            
            # Group by type
            plugin_type = plugin.plugin_type
            if plugin_type not in self.plugin_types:
                self.plugin_types[plugin_type] = []
            self.plugin_types[plugin_type].append(plugin.plugin_id)
            
            # Initialize if enabled
            if plugin.enabled:
                await plugin.initialize()
                
            logger.info(
                "Plugin registered",
                plugin_id=plugin.plugin_id,
                plugin_type=plugin_type,
                version=plugin.version
            )
            
        except Exception as e:
            logger.error("Error registering plugin", exc_info=e, plugin_id=plugin.plugin_id)
            raise
    
    async def unregister_plugin(self, plugin_id: str):
        """Unregister a plugin."""
        try:
            if plugin_id in self.plugins:
                plugin = self.plugins[plugin_id]
                await plugin.cleanup()
                
                # Remove from type registry
                plugin_type = plugin.plugin_type
                if plugin_type in self.plugin_types:
                    self.plugin_types[plugin_type].remove(plugin_id)
                    if not self.plugin_types[plugin_type]:
                        del self.plugin_types[plugin_type]
                
                del self.plugins[plugin_id]
                
                logger.info("Plugin unregistered", plugin_id=plugin_id)
                
        except Exception as e:
            logger.error("Error unregistering plugin", exc_info=e, plugin_id=plugin_id)
            raise
    
    def get_plugin(self, plugin_id: str) -> Optional[BasePlugin]:
        """Get a plugin by ID."""
        return self.plugins.get(plugin_id)
    
    def get_plugins_by_type(self, plugin_type: str) -> List[BasePlugin]:
        """Get all plugins of a specific type."""
        plugin_ids = self.plugin_types.get(plugin_type, [])
        return [self.plugins[pid] for pid in plugin_ids if pid in self.plugins]
    
    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all registered plugins."""
        return [
            {
                "plugin_id": plugin.plugin_id,
                "plugin_type": plugin.plugin_type,
                "version": plugin.version,
                "enabled": plugin.enabled
            }
            for plugin in self.plugins.values()
        ]


# Global plugin registry instance
plugin_registry = PluginRegistry()