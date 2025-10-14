"""
Advanced RAG (Retrieval-Augmented Generation) service with hybrid search,
re-ranking, query expansion, and citation tracking.
"""

import re
import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import asyncio
from rank_bm25 import BM25Okapi
import numpy as np

from core.config import get_settings
from core.logging_config import get_logger
from services.vector_store import VectorStore
from services.llm_service import LLMService

settings = get_settings()
logger = get_logger(__name__)


class RAGService:
    """Advanced RAG service with hybrid search and re-ranking."""
    
    def __init__(self):
        self.vector_store = VectorStore()
        self.llm_service = LLMService()
        
        # BM25 indexes for each domain
        self.bm25_indexes = {}
        self.bm25_documents = {}
        
        # Query expansion cache
        self.query_expansion_cache = {}
        
    async def add_documents(self, documents: List[Dict[str, Any]], domain: str):
        """
        Add documents to the RAG system.
        """
        try:
            # Process documents into chunks
            chunks = []
            for doc in documents:
                doc_chunks = await self._chunk_document(doc, domain)
                chunks.extend(doc_chunks)
            
            # Add to vector store
            await self.vector_store.add_chunks(chunks, domain)
            
            # Update BM25 index
            await self._update_bm25_index(chunks, domain)
            
            logger.info(
                "Documents added to RAG system",
                domain=domain,
                document_count=len(documents),
                chunk_count=len(chunks)
            )
            
        except Exception as e:
            logger.error("Error adding documents to RAG", exc_info=e, domain=domain)
            raise
    
    async def _chunk_document(self, document: Dict[str, Any], domain: str) -> List[Dict[str, Any]]:
        """
        Chunk a document into smaller pieces for better retrieval.
        """
        try:
            content = document.get("content", "")
            doc_id = document.get("id", str(uuid.uuid4()))
            
            # Domain-specific chunking strategies
            if domain == "legal":
                chunks = await self._chunk_legal_document(content, doc_id, document)
            elif domain == "medical":
                chunks = await self._chunk_medical_document(content, doc_id, document)
            elif domain == "financial":
                chunks = await self._chunk_financial_document(content, doc_id, document)
            else:
                chunks = await self._chunk_generic_document(content, doc_id, document)
            
            return chunks
            
        except Exception as e:
            logger.error("Error chunking document", exc_info=e, document_id=document.get("id"))
            return []
    
    async def _chunk_legal_document(self, content: str, doc_id: str, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Chunk legal documents by sections and clauses."""
        chunks = []
        
        # Split by common legal section markers
        section_patterns = [
            r'\n\s*(?:SECTION|Section|SEC\.)\s+\d+',
            r'\n\s*(?:ARTICLE|Article|ART\.)\s+\d+',
            r'\n\s*\d+\.\s+[A-Z]',  # Numbered sections
            r'\n\s*\([a-z]\)',      # Lettered subsections
        ]
        
        sections = [content]
        for pattern in section_patterns:
            new_sections = []
            for section in sections:
                new_sections.extend(re.split(pattern, section))
            sections = new_sections
        
        for i, section in enumerate(sections):
            if len(section.strip()) > 50:  # Minimum chunk size
                chunk = {
                    "id": f"{doc_id}_chunk_{i}",
                    "document_id": doc_id,
                    "content": section.strip(),
                    "metadata": {
                        "chunk_index": i,
                        "chunk_type": "legal_section",
                        "document_title": document.get("title", ""),
                        "document_type": document.get("type", ""),
                        "source": document.get("source", "")
                    }
                }
                chunks.append(chunk)
        
        return chunks
    
    async def _chunk_medical_document(self, content: str, doc_id: str, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Chunk medical documents by abstracts, methods, results, etc."""
        chunks = []
        
        # Medical document section patterns
        section_patterns = [
            r'\n\s*(?:ABSTRACT|Abstract)',
            r'\n\s*(?:INTRODUCTION|Introduction)',
            r'\n\s*(?:METHODS|Methods|METHODOLOGY|Methodology)',
            r'\n\s*(?:RESULTS|Results)',
            r'\n\s*(?:DISCUSSION|Discussion)',
            r'\n\s*(?:CONCLUSION|Conclusion|CONCLUSIONS|Conclusions)',
            r'\n\s*(?:REFERENCES|References)',
        ]
        
        # Try to split by medical sections first
        sections = [content]
        for pattern in section_patterns:
            new_sections = []
            for section in sections:
                parts = re.split(pattern, section)
                if len(parts) > 1:
                    new_sections.extend(parts)
                else:
                    new_sections.append(section)
            sections = new_sections
        
        # If no clear sections, use paragraph-based chunking
        if len(sections) <= 1:
            paragraphs = content.split('\n\n')
            sections = []
            current_chunk = ""
            
            for para in paragraphs:
                if len(current_chunk) + len(para) > 1000:  # Max chunk size
                    if current_chunk:
                        sections.append(current_chunk)
                    current_chunk = para
                else:
                    current_chunk += "\n\n" + para if current_chunk else para
            
            if current_chunk:
                sections.append(current_chunk)
        
        for i, section in enumerate(sections):
            if len(section.strip()) > 50:
                chunk = {
                    "id": f"{doc_id}_chunk_{i}",
                    "document_id": doc_id,
                    "content": section.strip(),
                    "metadata": {
                        "chunk_index": i,
                        "chunk_type": "medical_section",
                        "document_title": document.get("title", ""),
                        "authors": document.get("authors", []),
                        "journal": document.get("journal", ""),
                        "publication_date": document.get("publication_date", ""),
                        "doi": document.get("doi", "")
                    }
                }
                chunks.append(chunk)
        
        return chunks
    
    async def _chunk_financial_document(self, content: str, doc_id: str, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Chunk financial documents by statements, sections, etc."""
        chunks = []
        
        # Financial document patterns
        section_patterns = [
            r'\n\s*(?:EXECUTIVE SUMMARY|Executive Summary)',
            r'\n\s*(?:FINANCIAL HIGHLIGHTS|Financial Highlights)',
            r'\n\s*(?:INCOME STATEMENT|Income Statement)',
            r'\n\s*(?:BALANCE SHEET|Balance Sheet)',
            r'\n\s*(?:CASH FLOW|Cash Flow)',
            r'\n\s*(?:NOTES TO|Notes to)',
            r'\n\s*(?:RISK FACTORS|Risk Factors)',
            r'\n\s*(?:MANAGEMENT|Management)',
        ]
        
        sections = [content]
        for pattern in section_patterns:
            new_sections = []
            for section in sections:
                new_sections.extend(re.split(pattern, section))
            sections = new_sections
        
        # Also chunk by tables (common in financial docs)
        table_pattern = r'\n\s*\|.*\|\s*\n'
        
        for i, section in enumerate(sections):
            if len(section.strip()) > 50:
                chunk = {
                    "id": f"{doc_id}_chunk_{i}",
                    "document_id": doc_id,
                    "content": section.strip(),
                    "metadata": {
                        "chunk_index": i,
                        "chunk_type": "financial_section",
                        "document_title": document.get("title", ""),
                        "company": document.get("company", ""),
                        "fiscal_year": document.get("fiscal_year", ""),
                        "report_type": document.get("report_type", ""),
                        "filing_date": document.get("filing_date", "")
                    }
                }
                chunks.append(chunk)
        
        return chunks
    
    async def _chunk_generic_document(self, content: str, doc_id: str, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generic document chunking by paragraphs and sentences."""
        chunks = []
        
        # Split by paragraphs first
        paragraphs = content.split('\n\n')
        current_chunk = ""
        chunk_index = 0
        
        for para in paragraphs:
            # If adding this paragraph would exceed max size, create a chunk
            if len(current_chunk) + len(para) > 1000:
                if current_chunk:
                    chunk = {
                        "id": f"{doc_id}_chunk_{chunk_index}",
                        "document_id": doc_id,
                        "content": current_chunk.strip(),
                        "metadata": {
                            "chunk_index": chunk_index,
                            "chunk_type": "generic",
                            "document_title": document.get("title", ""),
                            "source": document.get("source", "")
                        }
                    }
                    chunks.append(chunk)
                    chunk_index += 1
                
                current_chunk = para
            else:
                current_chunk += "\n\n" + para if current_chunk else para
        
        # Add the last chunk
        if current_chunk:
            chunk = {
                "id": f"{doc_id}_chunk_{chunk_index}",
                "document_id": doc_id,
                "content": current_chunk.strip(),
                "metadata": {
                    "chunk_index": chunk_index,
                    "chunk_type": "generic",
                    "document_title": document.get("title", ""),
                    "source": document.get("source", "")
                }
            }
            chunks.append(chunk)
        
        return chunks
    
    async def _update_bm25_index(self, chunks: List[Dict[str, Any]], domain: str):
        """Update BM25 index for keyword search."""
        try:
            if domain not in self.bm25_documents:
                self.bm25_documents[domain] = []
            
            # Add new documents
            new_docs = []
            for chunk in chunks:
                doc_tokens = chunk["content"].lower().split()
                new_docs.append(doc_tokens)
                self.bm25_documents[domain].append({
                    "tokens": doc_tokens,
                    "chunk": chunk
                })
            
            # Rebuild BM25 index
            all_tokens = [doc["tokens"] for doc in self.bm25_documents[domain]]
            self.bm25_indexes[domain] = BM25Okapi(all_tokens)
            
            logger.info(
                "BM25 index updated",
                domain=domain,
                total_documents=len(self.bm25_documents[domain])
            )
            
        except Exception as e:
            logger.error("Error updating BM25 index", exc_info=e, domain=domain)
    
    async def retrieve(
        self,
        query: str,
        domain: str,
        top_k: int = 10,
        use_query_expansion: bool = True,
        use_reranking: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents using hybrid search.
        """
        try:
            # Expand query if enabled
            expanded_queries = [query]
            if use_query_expansion:
                expanded_queries = await self._expand_query(query, domain)
            
            # Perform hybrid search for each query
            all_results = []
            for expanded_query in expanded_queries:
                # Vector search
                vector_results = await self.vector_store.search(
                    expanded_query, domain, top_k=top_k * 2
                )
                
                # BM25 search
                bm25_results = await self._bm25_search(expanded_query, domain, top_k=top_k * 2)
                
                # Combine results
                combined_results = await self._combine_search_results(
                    vector_results, bm25_results, expanded_query
                )
                all_results.extend(combined_results)
            
            # Remove duplicates
            unique_results = {}
            for result in all_results:
                chunk_id = result["id"]
                if chunk_id not in unique_results or result["score"] > unique_results[chunk_id]["score"]:
                    unique_results[chunk_id] = result
            
            final_results = list(unique_results.values())
            
            # Re-rank if enabled
            if use_reranking and len(final_results) > 1:
                final_results = await self._rerank_results(query, final_results, domain)
            
            # Sort by score and limit
            final_results.sort(key=lambda x: x["score"], reverse=True)
            final_results = final_results[:top_k]
            
            # Add citations
            for result in final_results:
                result["citation"] = await self._generate_citation(result)
            
            logger.info(
                "RAG retrieval completed",
                query=query,
                domain=domain,
                result_count=len(final_results),
                expanded_queries=len(expanded_queries)
            )
            
            return final_results
            
        except Exception as e:
            logger.error("Error in RAG retrieval", exc_info=e, query=query, domain=domain)
            return []
    
    async def _expand_query(self, query: str, domain: str) -> List[str]:
        """
        Expand query using LLM to generate related queries.
        """
        try:
            # Check cache first
            cache_key = f"{domain}:{query}"
            if cache_key in self.query_expansion_cache:
                return self.query_expansion_cache[cache_key]
            
            # Domain-specific expansion prompts
            expansion_prompts = {
                "legal": f"""
                Given this legal query: "{query}"
                Generate 2-3 related legal queries that might help find relevant information.
                Focus on legal terminology, synonyms, and related concepts.
                Return only the queries, one per line.
                """,
                "medical": f"""
                Given this medical query: "{query}"
                Generate 2-3 related medical queries using medical terminology and synonyms.
                Consider related conditions, treatments, or medical concepts.
                Return only the queries, one per line.
                """,
                "financial": f"""
                Given this financial query: "{query}"
                Generate 2-3 related financial queries using financial terminology.
                Consider related financial concepts, metrics, or analysis terms.
                Return only the queries, one per line.
                """
            }
            
            prompt = expansion_prompts.get(domain, f"""
            Given this query: "{query}"
            Generate 2-3 related queries that might help find relevant information.
            Return only the queries, one per line.
            """)
            
            response = await self.llm_service.generate_response(
                prompt,
                max_tokens=200,
                temperature=0.7
            )
            
            # Parse expanded queries
            expanded_queries = [query]  # Always include original
            if response:
                lines = response.strip().split('\n')
                for line in lines:
                    line = line.strip().strip('"').strip("'")
                    if line and line != query:
                        expanded_queries.append(line)
            
            # Cache the result
            self.query_expansion_cache[cache_key] = expanded_queries
            
            return expanded_queries
            
        except Exception as e:
            logger.error("Error expanding query", exc_info=e, query=query)
            return [query]
    
    async def _bm25_search(self, query: str, domain: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Perform BM25 keyword search.
        """
        try:
            if domain not in self.bm25_indexes:
                return []
            
            query_tokens = query.lower().split()
            scores = self.bm25_indexes[domain].get_scores(query_tokens)
            
            # Get top results
            top_indices = np.argsort(scores)[::-1][:top_k]
            
            results = []
            for idx in top_indices:
                if scores[idx] > 0:  # Only include results with positive scores
                    chunk = self.bm25_documents[domain][idx]["chunk"]
                    results.append({
                        "id": chunk["id"],
                        "content": chunk["content"],
                        "metadata": chunk["metadata"],
                        "score": float(scores[idx]),
                        "source": "bm25"
                    })
            
            return results
            
        except Exception as e:
            logger.error("Error in BM25 search", exc_info=e, query=query, domain=domain)
            return []
    
    async def _combine_search_results(
        self,
        vector_results: List[Dict[str, Any]],
        bm25_results: List[Dict[str, Any]],
        query: str
    ) -> List[Dict[str, Any]]:
        """
        Combine vector and BM25 search results using reciprocal rank fusion.
        """
        try:
            # Reciprocal Rank Fusion (RRF)
            k = 60  # RRF parameter
            
            # Create rank maps
            vector_ranks = {result["id"]: i + 1 for i, result in enumerate(vector_results)}
            bm25_ranks = {result["id"]: i + 1 for i, result in enumerate(bm25_results)}
            
            # Combine all unique results
            all_results = {}
            
            # Add vector results
            for result in vector_results:
                result_id = result["id"]
                all_results[result_id] = result.copy()
                all_results[result_id]["vector_score"] = result["score"]
                all_results[result_id]["bm25_score"] = 0.0
            
            # Add BM25 results
            for result in bm25_results:
                result_id = result["id"]
                if result_id in all_results:
                    all_results[result_id]["bm25_score"] = result["score"]
                else:
                    all_results[result_id] = result.copy()
                    all_results[result_id]["vector_score"] = 0.0
                    all_results[result_id]["bm25_score"] = result["score"]
            
            # Calculate RRF scores
            for result_id, result in all_results.items():
                rrf_score = 0.0
                
                if result_id in vector_ranks:
                    rrf_score += 1.0 / (k + vector_ranks[result_id])
                
                if result_id in bm25_ranks:
                    rrf_score += 1.0 / (k + bm25_ranks[result_id])
                
                result["score"] = rrf_score
                result["fusion_method"] = "rrf"
            
            return list(all_results.values())
            
        except Exception as e:
            logger.error("Error combining search results", exc_info=e)
            return vector_results + bm25_results
    
    async def _rerank_results(
        self,
        query: str,
        results: List[Dict[str, Any]],
        domain: str
    ) -> List[Dict[str, Any]]:
        """
        Re-rank results using LLM-based relevance scoring.
        """
        try:
            if len(results) <= 1:
                return results
            
            # Prepare reranking prompt
            context_items = []
            for i, result in enumerate(results[:10]):  # Limit to top 10 for reranking
                context_items.append(f"[{i+1}] {result['content'][:500]}...")
            
            context_text = "\n\n".join(context_items)
            
            rerank_prompt = f"""
            Query: "{query}"
            Domain: {domain}
            
            Please rank the following text passages by their relevance to the query.
            Return only the numbers (1, 2, 3, etc.) in order of relevance, most relevant first.
            
            Passages:
            {context_text}
            
            Ranking (most relevant first):
            """
            
            response = await self.llm_service.generate_response(
                rerank_prompt,
                max_tokens=100,
                temperature=0.1
            )
            
            if response:
                # Parse ranking
                ranking_text = response.strip()
                ranking_numbers = re.findall(r'\d+', ranking_text)
                
                if ranking_numbers:
                    # Reorder results based on ranking
                    reranked_results = []
                    used_indices = set()
                    
                    for rank_str in ranking_numbers:
                        try:
                            idx = int(rank_str) - 1  # Convert to 0-based index
                            if 0 <= idx < len(results) and idx not in used_indices:
                                result = results[idx].copy()
                                result["rerank_score"] = len(ranking_numbers) - len(reranked_results)
                                reranked_results.append(result)
                                used_indices.add(idx)
                        except ValueError:
                            continue
                    
                    # Add any remaining results
                    for i, result in enumerate(results):
                        if i not in used_indices:
                            result_copy = result.copy()
                            result_copy["rerank_score"] = 0
                            reranked_results.append(result_copy)
                    
                    return reranked_results
            
            return results
            
        except Exception as e:
            logger.error("Error reranking results", exc_info=e)
            return results
    
    async def _generate_citation(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate citation information for a result.
        """
        try:
            metadata = result.get("metadata", {})
            
            citation = {
                "id": result["id"],
                "document_id": metadata.get("document_id"),
                "title": metadata.get("document_title", "Unknown Document"),
                "chunk_index": metadata.get("chunk_index", 0),
                "source": metadata.get("source", ""),
                "confidence": result.get("score", 0.0)
            }
            
            # Add domain-specific citation fields
            if "authors" in metadata:
                citation["authors"] = metadata["authors"]
            if "journal" in metadata:
                citation["journal"] = metadata["journal"]
            if "doi" in metadata:
                citation["doi"] = metadata["doi"]
            if "company" in metadata:
                citation["company"] = metadata["company"]
            if "fiscal_year" in metadata:
                citation["fiscal_year"] = metadata["fiscal_year"]
            
            return citation
            
        except Exception as e:
            logger.error("Error generating citation", exc_info=e)
            return {"id": result.get("id", "unknown"), "title": "Unknown Document"}
    
    async def delete_document(self, document_id: str):
        """
        Delete a document from the RAG system.
        """
        try:
            # Delete from vector store
            await self.vector_store.delete_document(document_id)
            
            # Remove from BM25 indexes
            for domain in self.bm25_documents:
                # Remove documents with matching document_id
                self.bm25_documents[domain] = [
                    doc for doc in self.bm25_documents[domain]
                    if doc["chunk"]["metadata"].get("document_id") != document_id
                ]
                
                # Rebuild BM25 index
                if self.bm25_documents[domain]:
                    all_tokens = [doc["tokens"] for doc in self.bm25_documents[domain]]
                    self.bm25_indexes[domain] = BM25Okapi(all_tokens)
                else:
                    self.bm25_indexes[domain] = None
            
            logger.info("Document deleted from RAG system", document_id=document_id)
            
        except Exception as e:
            logger.error("Error deleting document from RAG", exc_info=e, document_id=document_id)
            raise
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get RAG system statistics.
        """
        try:
            stats = {
                "vector_store": await self.vector_store.get_stats(),
                "bm25": {},
                "query_expansion_cache_size": len(self.query_expansion_cache)
            }
            
            # BM25 stats
            for domain, documents in self.bm25_documents.items():
                stats["bm25"][domain] = {
                    "document_count": len(documents),
                    "has_index": domain in self.bm25_indexes and self.bm25_indexes[domain] is not None
                }
            
            return stats
            
        except Exception as e:
            logger.error("Error getting RAG stats", exc_info=e)
            return {"error": str(e)}