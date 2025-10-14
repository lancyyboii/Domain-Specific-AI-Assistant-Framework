"""
Vector store service for managing embeddings and similarity search.
"""

import uuid
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import pinecone
import weaviate
import faiss
from sentence_transformers import SentenceTransformer

from core.config import get_settings
from core.logging_config import get_logger

settings = get_settings()
logger = get_logger(__name__)


class VectorStore:
    """Service for managing vector embeddings and similarity search."""
    
    def __init__(self):
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.embedding_dim = 384  # Dimension for all-MiniLM-L6-v2
        
        # Initialize vector databases
        self._init_pinecone()
        self._init_weaviate()
        self._init_faiss()
        
    def _init_pinecone(self):
        """Initialize Pinecone client."""
        try:
            if settings.PINECONE_API_KEY:
                pinecone.init(
                    api_key=settings.PINECONE_API_KEY,
                    environment=settings.PINECONE_ENVIRONMENT
                )
                self.pinecone_index = pinecone.Index(settings.PINECONE_INDEX_NAME)
                logger.info("Pinecone initialized successfully")
            else:
                self.pinecone_index = None
                logger.warning("Pinecone API key not provided")
        except Exception as e:
            logger.error("Failed to initialize Pinecone", exc_info=e)
            self.pinecone_index = None
    
    def _init_weaviate(self):
        """Initialize Weaviate client."""
        try:
            if settings.WEAVIATE_URL:
                self.weaviate_client = weaviate.Client(
                    url=settings.WEAVIATE_URL,
                    auth_client_secret=weaviate.AuthApiKey(api_key=settings.WEAVIATE_API_KEY) if settings.WEAVIATE_API_KEY else None
                )
                logger.info("Weaviate initialized successfully")
            else:
                self.weaviate_client = None
                logger.warning("Weaviate URL not provided")
        except Exception as e:
            logger.error("Failed to initialize Weaviate", exc_info=e)
            self.weaviate_client = None
    
    def _init_faiss(self):
        """Initialize FAISS index for local vector storage."""
        try:
            # Create FAISS index for each domain
            self.faiss_indexes = {}
            self.faiss_metadata = {}
            
            for domain in ["legal", "medical", "financial"]:
                index = faiss.IndexFlatIP(self.embedding_dim)  # Inner product for cosine similarity
                self.faiss_indexes[domain] = index
                self.faiss_metadata[domain] = []
                
            logger.info("FAISS indexes initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize FAISS", exc_info=e)
            self.faiss_indexes = {}
            self.faiss_metadata = {}
    
    async def add_chunks(self, chunks: List[Dict[str, Any]], domain: str):
        """
        Add text chunks to vector store.
        """
        try:
            if not chunks:
                return
            
            # Generate embeddings
            texts = [chunk["content"] for chunk in chunks]
            embeddings = self.embedding_model.encode(texts, convert_to_tensor=False)
            
            # Add to FAISS (local storage)
            await self._add_to_faiss(chunks, embeddings, domain)
            
            # Add to Pinecone if available
            if self.pinecone_index:
                await self._add_to_pinecone(chunks, embeddings, domain)
            
            # Add to Weaviate if available
            if self.weaviate_client:
                await self._add_to_weaviate(chunks, embeddings, domain)
            
            logger.info(
                "Chunks added to vector store",
                domain=domain,
                chunk_count=len(chunks),
                embedding_dim=len(embeddings[0])
            )
            
        except Exception as e:
            logger.error("Error adding chunks to vector store", exc_info=e, domain=domain)
            raise
    
    async def _add_to_faiss(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray, domain: str):
        """Add chunks to FAISS index."""
        try:
            if domain not in self.faiss_indexes:
                return
            
            # Normalize embeddings for cosine similarity
            embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
            
            # Add to index
            self.faiss_indexes[domain].add(embeddings.astype('float32'))
            
            # Store metadata
            for i, chunk in enumerate(chunks):
                metadata = {
                    "id": chunk.get("id", str(uuid.uuid4())),
                    "document_id": chunk.get("document_id"),
                    "content": chunk["content"],
                    "metadata": chunk.get("metadata", {}),
                    "domain": domain,
                    "created_at": datetime.utcnow().isoformat()
                }
                self.faiss_metadata[domain].append(metadata)
                
        except Exception as e:
            logger.error("Error adding to FAISS", exc_info=e)
            raise
    
    async def _add_to_pinecone(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray, domain: str):
        """Add chunks to Pinecone index."""
        try:
            vectors = []
            for i, chunk in enumerate(chunks):
                vector_id = chunk.get("id", str(uuid.uuid4()))
                metadata = {
                    "document_id": chunk.get("document_id"),
                    "content": chunk["content"][:1000],  # Pinecone metadata size limit
                    "domain": domain,
                    "created_at": datetime.utcnow().isoformat()
                }
                metadata.update(chunk.get("metadata", {}))
                
                vectors.append({
                    "id": vector_id,
                    "values": embeddings[i].tolist(),
                    "metadata": metadata
                })
            
            # Upsert in batches
            batch_size = 100
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                self.pinecone_index.upsert(vectors=batch, namespace=domain)
                
        except Exception as e:
            logger.error("Error adding to Pinecone", exc_info=e)
            raise
    
    async def _add_to_weaviate(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray, domain: str):
        """Add chunks to Weaviate."""
        try:
            # Create class if it doesn't exist
            class_name = f"Document_{domain.capitalize()}"
            
            if not self.weaviate_client.schema.exists(class_name):
                class_schema = {
                    "class": class_name,
                    "properties": [
                        {"name": "content", "dataType": ["text"]},
                        {"name": "document_id", "dataType": ["string"]},
                        {"name": "domain", "dataType": ["string"]},
                        {"name": "created_at", "dataType": ["string"]}
                    ],
                    "vectorizer": "none"  # We provide our own vectors
                }
                self.weaviate_client.schema.create_class(class_schema)
            
            # Add objects
            with self.weaviate_client.batch as batch:
                for i, chunk in enumerate(chunks):
                    properties = {
                        "content": chunk["content"],
                        "document_id": chunk.get("document_id"),
                        "domain": domain,
                        "created_at": datetime.utcnow().isoformat()
                    }
                    
                    batch.add_data_object(
                        data_object=properties,
                        class_name=class_name,
                        vector=embeddings[i].tolist()
                    )
                    
        except Exception as e:
            logger.error("Error adding to Weaviate", exc_info=e)
            raise
    
    async def search(
        self,
        query: str,
        domain: str,
        top_k: int = 10,
        score_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks.
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query], convert_to_tensor=False)[0]
            
            # Search in FAISS (primary)
            results = await self._search_faiss(query_embedding, domain, top_k, score_threshold)
            
            # If FAISS doesn't have enough results, try other stores
            if len(results) < top_k:
                if self.pinecone_index:
                    pinecone_results = await self._search_pinecone(query_embedding, domain, top_k)
                    results.extend(pinecone_results)
                
                if self.weaviate_client:
                    weaviate_results = await self._search_weaviate(query_embedding, domain, top_k)
                    results.extend(weaviate_results)
            
            # Remove duplicates and sort by score
            seen_ids = set()
            unique_results = []
            for result in results:
                if result["id"] not in seen_ids:
                    seen_ids.add(result["id"])
                    unique_results.append(result)
            
            # Sort by score and limit
            unique_results.sort(key=lambda x: x["score"], reverse=True)
            return unique_results[:top_k]
            
        except Exception as e:
            logger.error("Error searching vector store", exc_info=e, query=query, domain=domain)
            return []
    
    async def _search_faiss(
        self,
        query_embedding: np.ndarray,
        domain: str,
        top_k: int,
        score_threshold: float
    ) -> List[Dict[str, Any]]:
        """Search FAISS index."""
        try:
            if domain not in self.faiss_indexes or self.faiss_indexes[domain].ntotal == 0:
                return []
            
            # Normalize query embedding
            query_embedding = query_embedding / np.linalg.norm(query_embedding)
            query_embedding = query_embedding.reshape(1, -1).astype('float32')
            
            # Search
            scores, indices = self.faiss_indexes[domain].search(query_embedding, min(top_k, self.faiss_indexes[domain].ntotal))
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0 and score >= score_threshold:
                    metadata = self.faiss_metadata[domain][idx]
                    results.append({
                        "id": metadata["id"],
                        "content": metadata["content"],
                        "metadata": metadata["metadata"],
                        "score": float(score),
                        "source": "faiss"
                    })
            
            return results
            
        except Exception as e:
            logger.error("Error searching FAISS", exc_info=e)
            return []
    
    async def _search_pinecone(
        self,
        query_embedding: np.ndarray,
        domain: str,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """Search Pinecone index."""
        try:
            response = self.pinecone_index.query(
                vector=query_embedding.tolist(),
                top_k=top_k,
                namespace=domain,
                include_metadata=True
            )
            
            results = []
            for match in response.matches:
                results.append({
                    "id": match.id,
                    "content": match.metadata.get("content", ""),
                    "metadata": {k: v for k, v in match.metadata.items() if k != "content"},
                    "score": float(match.score),
                    "source": "pinecone"
                })
            
            return results
            
        except Exception as e:
            logger.error("Error searching Pinecone", exc_info=e)
            return []
    
    async def _search_weaviate(
        self,
        query_embedding: np.ndarray,
        domain: str,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """Search Weaviate."""
        try:
            class_name = f"Document_{domain.capitalize()}"
            
            response = self.weaviate_client.query.get(class_name, ["content", "document_id", "domain"]) \
                .with_near_vector({"vector": query_embedding.tolist()}) \
                .with_limit(top_k) \
                .with_additional(["certainty"]) \
                .do()
            
            results = []
            if "data" in response and "Get" in response["data"]:
                for item in response["data"]["Get"][class_name]:
                    results.append({
                        "id": str(uuid.uuid4()),  # Weaviate doesn't return IDs in this format
                        "content": item.get("content", ""),
                        "metadata": {"document_id": item.get("document_id")},
                        "score": float(item["_additional"]["certainty"]),
                        "source": "weaviate"
                    })
            
            return results
            
        except Exception as e:
            logger.error("Error searching Weaviate", exc_info=e)
            return []
    
    async def delete_document(self, document_id: str):
        """
        Delete all chunks for a document.
        """
        try:
            # Delete from FAISS
            for domain in self.faiss_metadata:
                # Find indices to remove
                indices_to_remove = []
                for i, metadata in enumerate(self.faiss_metadata[domain]):
                    if metadata.get("document_id") == document_id:
                        indices_to_remove.append(i)
                
                # Remove from metadata (in reverse order to maintain indices)
                for i in reversed(indices_to_remove):
                    del self.faiss_metadata[domain][i]
                
                # Note: FAISS doesn't support deletion, so we'd need to rebuild the index
                # For now, we just remove from metadata
            
            # Delete from Pinecone
            if self.pinecone_index:
                for domain in ["legal", "medical", "financial"]:
                    try:
                        # Query to find vectors with this document_id
                        query_response = self.pinecone_index.query(
                            vector=[0.0] * self.embedding_dim,  # Dummy vector
                            top_k=10000,  # Large number to get all
                            namespace=domain,
                            filter={"document_id": document_id},
                            include_metadata=False
                        )
                        
                        # Delete found vectors
                        if query_response.matches:
                            ids_to_delete = [match.id for match in query_response.matches]
                            self.pinecone_index.delete(ids=ids_to_delete, namespace=domain)
                            
                    except Exception as e:
                        logger.warning("Error deleting from Pinecone", exc_info=e, domain=domain)
            
            # Delete from Weaviate
            if self.weaviate_client:
                for domain in ["legal", "medical", "financial"]:
                    try:
                        class_name = f"Document_{domain.capitalize()}"
                        self.weaviate_client.batch.delete_objects(
                            class_name=class_name,
                            where={"path": ["document_id"], "operator": "Equal", "valueString": document_id}
                        )
                    except Exception as e:
                        logger.warning("Error deleting from Weaviate", exc_info=e, domain=domain)
            
            logger.info("Document deleted from vector store", document_id=document_id)
            
        except Exception as e:
            logger.error("Error deleting document from vector store", exc_info=e, document_id=document_id)
            raise
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get vector store statistics.
        """
        try:
            stats = {
                "faiss": {},
                "pinecone": {},
                "weaviate": {}
            }
            
            # FAISS stats
            for domain, index in self.faiss_indexes.items():
                stats["faiss"][domain] = {
                    "total_vectors": index.ntotal,
                    "dimension": index.d,
                    "metadata_count": len(self.faiss_metadata.get(domain, []))
                }
            
            # Pinecone stats
            if self.pinecone_index:
                try:
                    index_stats = self.pinecone_index.describe_index_stats()
                    stats["pinecone"] = index_stats
                except Exception as e:
                    logger.warning("Error getting Pinecone stats", exc_info=e)
                    stats["pinecone"] = {"error": str(e)}
            
            # Weaviate stats
            if self.weaviate_client:
                try:
                    weaviate_stats = {}
                    for domain in ["legal", "medical", "financial"]:
                        class_name = f"Document_{domain.capitalize()}"
                        if self.weaviate_client.schema.exists(class_name):
                            result = self.weaviate_client.query.aggregate(class_name).with_meta_count().do()
                            count = result["data"]["Aggregate"][class_name][0]["meta"]["count"]
                            weaviate_stats[domain] = {"count": count}
                    stats["weaviate"] = weaviate_stats
                except Exception as e:
                    logger.warning("Error getting Weaviate stats", exc_info=e)
                    stats["weaviate"] = {"error": str(e)}
            
            return stats
            
        except Exception as e:
            logger.error("Error getting vector store stats", exc_info=e)
            return {"error": str(e)}