"""
Document processing service for handling various document types with domain-specific processing.
"""

import os
import re
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path
import hashlib

# Document processing libraries
import PyPDF2
from docx import Document as DocxDocument
from bs4 import BeautifulSoup
import markdown
import json

from ..core.base_classes import BaseDocumentProcessor
from ..core.config import settings
from ..services.llm_service import LLMService


class DocumentProcessor(BaseDocumentProcessor):
    """
    Advanced document processor with domain-specific processing capabilities.
    
    Supports:
    - PDF, DOCX, TXT, HTML, MD files
    - Domain-specific chunking strategies
    - Metadata extraction
    - Content cleaning and preprocessing
    - OCR for scanned documents (future enhancement)
    """
    
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.supported_formats = ['.pdf', '.docx', '.txt', '.html', '.md', '.json']
        
        # Domain-specific chunking configurations
        self.chunking_configs = {
            "legal": {
                "chunk_size": 1000,
                "overlap": 200,
                "separators": ["\n\n", "\n", ". ", " "],
                "preserve_sections": True,
                "section_headers": ["ARTICLE", "SECTION", "CLAUSE", "WHEREAS", "NOW THEREFORE"]
            },
            "medical": {
                "chunk_size": 800,
                "overlap": 150,
                "separators": ["\n\n", "\n", ". ", " "],
                "preserve_sections": True,
                "section_headers": ["ABSTRACT", "INTRODUCTION", "METHODS", "RESULTS", "DISCUSSION", "CONCLUSION"]
            },
            "financial": {
                "chunk_size": 1200,
                "overlap": 250,
                "separators": ["\n\n", "\n", ". ", " "],
                "preserve_sections": True,
                "section_headers": ["EXECUTIVE SUMMARY", "FINANCIAL HIGHLIGHTS", "RISK FACTORS", "MANAGEMENT DISCUSSION"]
            },
            "general": {
                "chunk_size": 1000,
                "overlap": 200,
                "separators": ["\n\n", "\n", ". ", " "],
                "preserve_sections": False,
                "section_headers": []
            }
        }
    
    async def process_document(
        self,
        file_path: str,
        domain: str = "general",
        extract_metadata: bool = True
    ) -> Dict[str, Any]:
        """Process a document and return structured content with metadata."""
        
        try:
            # Validate file
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            file_extension = Path(file_path).suffix.lower()
            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")
            
            # Extract raw content
            raw_content = await self._extract_content(file_path, file_extension)
            
            # Clean and preprocess content
            cleaned_content = self._clean_content(raw_content, domain)
            
            # Extract metadata
            metadata = {}
            if extract_metadata:
                metadata = await self._extract_metadata(file_path, cleaned_content, domain)
            
            # Chunk content using domain-specific strategy
            chunks = self._chunk_content(cleaned_content, domain)
            
            # Generate document summary
            summary = await self._generate_summary(cleaned_content, domain)
            
            # Calculate document hash for deduplication
            doc_hash = self._calculate_hash(cleaned_content)
            
            return {
                "file_path": file_path,
                "file_name": Path(file_path).name,
                "file_extension": file_extension,
                "domain": domain,
                "raw_content": raw_content,
                "cleaned_content": cleaned_content,
                "chunks": chunks,
                "metadata": metadata,
                "summary": summary,
                "document_hash": doc_hash,
                "processing_timestamp": datetime.now().isoformat(),
                "chunk_count": len(chunks),
                "content_length": len(cleaned_content)
            }
            
        except Exception as e:
            return {
                "error": f"Document processing failed: {str(e)}",
                "file_path": file_path,
                "processing_timestamp": datetime.now().isoformat()
            }
    
    async def _extract_content(self, file_path: str, file_extension: str) -> str:
        """Extract raw content from different file types."""
        
        if file_extension == '.pdf':
            return await self._extract_pdf_content(file_path)
        elif file_extension == '.docx':
            return await self._extract_docx_content(file_path)
        elif file_extension == '.txt':
            return await self._extract_txt_content(file_path)
        elif file_extension == '.html':
            return await self._extract_html_content(file_path)
        elif file_extension == '.md':
            return await self._extract_markdown_content(file_path)
        elif file_extension == '.json':
            return await self._extract_json_content(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {file_extension}")
    
    async def _extract_pdf_content(self, file_path: str) -> str:
        """Extract content from PDF files."""
        try:
            content = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    content += page.extract_text() + "\n"
            return content
        except Exception as e:
            raise Exception(f"PDF extraction failed: {str(e)}")
    
    async def _extract_docx_content(self, file_path: str) -> str:
        """Extract content from DOCX files."""
        try:
            doc = DocxDocument(file_path)
            content = ""
            for paragraph in doc.paragraphs:
                content += paragraph.text + "\n"
            return content
        except Exception as e:
            raise Exception(f"DOCX extraction failed: {str(e)}")
    
    async def _extract_txt_content(self, file_path: str) -> str:
        """Extract content from text files."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, 'r', encoding='latin-1') as file:
                return file.read()
        except Exception as e:
            raise Exception(f"TXT extraction failed: {str(e)}")
    
    async def _extract_html_content(self, file_path: str) -> str:
        """Extract content from HTML files."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                html_content = file.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text content
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text
        except Exception as e:
            raise Exception(f"HTML extraction failed: {str(e)}")
    
    async def _extract_markdown_content(self, file_path: str) -> str:
        """Extract content from Markdown files."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                md_content = file.read()
            
            # Convert markdown to HTML then extract text
            html = markdown.markdown(md_content)
            soup = BeautifulSoup(html, 'html.parser')
            return soup.get_text()
        except Exception as e:
            raise Exception(f"Markdown extraction failed: {str(e)}")
    
    async def _extract_json_content(self, file_path: str) -> str:
        """Extract content from JSON files."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                json_data = json.load(file)
            
            # Convert JSON to readable text
            if isinstance(json_data, dict):
                content = ""
                for key, value in json_data.items():
                    content += f"{key}: {str(value)}\n"
                return content
            else:
                return str(json_data)
        except Exception as e:
            raise Exception(f"JSON extraction failed: {str(e)}")
    
    def _clean_content(self, content: str, domain: str) -> str:
        """Clean and preprocess content based on domain."""
        
        # Basic cleaning
        content = re.sub(r'\s+', ' ', content)  # Normalize whitespace
        content = re.sub(r'\n\s*\n', '\n\n', content)  # Normalize line breaks
        content = content.strip()
        
        # Domain-specific cleaning
        if domain == "legal":
            content = self._clean_legal_content(content)
        elif domain == "medical":
            content = self._clean_medical_content(content)
        elif domain == "financial":
            content = self._clean_financial_content(content)
        
        return content
    
    def _clean_legal_content(self, content: str) -> str:
        """Clean legal document content."""
        # Preserve legal formatting and structure
        # Remove excessive whitespace but preserve paragraph structure
        content = re.sub(r'[ \t]+', ' ', content)
        
        # Preserve section numbering
        content = re.sub(r'(\d+\.\d+)', r'\n\1', content)
        
        return content
    
    def _clean_medical_content(self, content: str) -> str:
        """Clean medical document content."""
        # Preserve medical terminology and abbreviations
        # Remove figure/table references that might be broken
        content = re.sub(r'\(Fig\.\s*\d+\)', '', content)
        content = re.sub(r'\(Table\s*\d+\)', '', content)
        
        return content
    
    def _clean_financial_content(self, content: str) -> str:
        """Clean financial document content."""
        # Preserve financial data formatting
        # Normalize currency symbols and numbers
        content = re.sub(r'\$\s+', '$', content)
        content = re.sub(r'%\s+', '%', content)
        
        return content
    
    def _chunk_content(self, content: str, domain: str) -> List[Dict[str, Any]]:
        """Chunk content using domain-specific strategies."""
        
        config = self.chunking_configs.get(domain, self.chunking_configs["general"])
        
        chunks = []
        
        if config["preserve_sections"] and config["section_headers"]:
            chunks = self._chunk_by_sections(content, config)
        else:
            chunks = self._chunk_by_size(content, config)
        
        # Add chunk metadata
        for i, chunk in enumerate(chunks):
            chunk.update({
                "chunk_id": i,
                "domain": domain,
                "chunk_length": len(chunk["content"]),
                "chunk_type": chunk.get("chunk_type", "content")
            })
        
        return chunks
    
    def _chunk_by_sections(self, content: str, config: Dict) -> List[Dict[str, Any]]:
        """Chunk content by preserving document sections."""
        
        chunks = []
        section_headers = config["section_headers"]
        
        # Find section boundaries
        sections = []
        current_section = {"header": "", "content": "", "start_pos": 0}
        
        lines = content.split('\n')
        current_content = []
        
        for line in lines:
            line_upper = line.strip().upper()
            
            # Check if line is a section header
            is_header = any(header in line_upper for header in section_headers)
            
            if is_header and current_content:
                # Save previous section
                current_section["content"] = '\n'.join(current_content)
                sections.append(current_section.copy())
                
                # Start new section
                current_section = {
                    "header": line.strip(),
                    "content": "",
                    "start_pos": len('\n'.join(current_content))
                }
                current_content = []
            else:
                current_content.append(line)
        
        # Add final section
        if current_content:
            current_section["content"] = '\n'.join(current_content)
            sections.append(current_section)
        
        # Chunk each section
        for section in sections:
            if len(section["content"]) > config["chunk_size"]:
                # Large section - split further
                section_chunks = self._split_large_section(section["content"], config)
                for chunk_content in section_chunks:
                    chunks.append({
                        "content": chunk_content,
                        "section_header": section["header"],
                        "chunk_type": "section_content"
                    })
            else:
                # Small section - keep as single chunk
                chunks.append({
                    "content": section["content"],
                    "section_header": section["header"],
                    "chunk_type": "section_content"
                })
        
        return chunks
    
    def _chunk_by_size(self, content: str, config: Dict) -> List[Dict[str, Any]]:
        """Chunk content by size with overlap."""
        
        chunks = []
        chunk_size = config["chunk_size"]
        overlap = config["overlap"]
        separators = config["separators"]
        
        start = 0
        while start < len(content):
            end = start + chunk_size
            
            if end >= len(content):
                # Last chunk
                chunk_content = content[start:]
            else:
                # Find good break point
                chunk_content = content[start:end]
                
                # Try to break at separators
                for separator in separators:
                    last_sep = chunk_content.rfind(separator)
                    if last_sep > chunk_size * 0.7:  # Don't break too early
                        chunk_content = content[start:start + last_sep + len(separator)]
                        break
            
            if chunk_content.strip():
                chunks.append({
                    "content": chunk_content.strip(),
                    "start_pos": start,
                    "end_pos": start + len(chunk_content),
                    "chunk_type": "content"
                })
            
            # Move start position with overlap
            start = start + len(chunk_content) - overlap
            if start >= len(content):
                break
        
        return chunks
    
    def _split_large_section(self, content: str, config: Dict) -> List[str]:
        """Split large sections into smaller chunks."""
        
        chunks = []
        chunk_size = config["chunk_size"]
        overlap = config["overlap"]
        separators = config["separators"]
        
        start = 0
        while start < len(content):
            end = start + chunk_size
            
            if end >= len(content):
                chunks.append(content[start:])
                break
            
            chunk = content[start:end]
            
            # Find good break point
            for separator in separators:
                last_sep = chunk.rfind(separator)
                if last_sep > chunk_size * 0.7:
                    chunk = content[start:start + last_sep + len(separator)]
                    break
            
            chunks.append(chunk.strip())
            start = start + len(chunk) - overlap
        
        return chunks
    
    async def _extract_metadata(self, file_path: str, content: str, domain: str) -> Dict[str, Any]:
        """Extract metadata from document content."""
        
        metadata = {
            "file_size": os.path.getsize(file_path),
            "creation_time": datetime.fromtimestamp(os.path.getctime(file_path)).isoformat(),
            "modification_time": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat(),
            "word_count": len(content.split()),
            "character_count": len(content),
            "domain": domain
        }
        
        # Domain-specific metadata extraction
        if domain == "legal":
            metadata.update(await self._extract_legal_metadata(content))
        elif domain == "medical":
            metadata.update(await self._extract_medical_metadata(content))
        elif domain == "financial":
            metadata.update(await self._extract_financial_metadata(content))
        
        return metadata
    
    async def _extract_legal_metadata(self, content: str) -> Dict[str, Any]:
        """Extract legal document metadata."""
        
        metadata = {}
        
        # Extract dates
        date_patterns = [
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            r'\b\d{4}-\d{2}-\d{2}\b',
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b'
        ]
        
        dates = []
        for pattern in date_patterns:
            dates.extend(re.findall(pattern, content, re.IGNORECASE))
        
        metadata["dates_found"] = dates[:10]  # Limit to first 10 dates
        
        # Extract parties (simplified)
        party_patterns = [
            r'(?:BETWEEN|between)\s+([^,\n]+?)(?:\s+and\s+|\s+,)',
            r'(?:Plaintiff|PLAINTIFF)[:\s]+([^,\n]+)',
            r'(?:Defendant|DEFENDANT)[:\s]+([^,\n]+)'
        ]
        
        parties = []
        for pattern in party_patterns:
            parties.extend(re.findall(pattern, content, re.IGNORECASE))
        
        metadata["parties"] = [party.strip() for party in parties[:5]]
        
        # Document type detection
        doc_types = {
            "contract": ["agreement", "contract", "terms and conditions"],
            "litigation": ["complaint", "motion", "brief", "pleading"],
            "corporate": ["bylaws", "articles of incorporation", "merger"],
            "regulatory": ["regulation", "compliance", "filing"]
        }
        
        detected_types = []
        content_lower = content.lower()
        for doc_type, keywords in doc_types.items():
            if any(keyword in content_lower for keyword in keywords):
                detected_types.append(doc_type)
        
        metadata["document_types"] = detected_types
        
        return metadata
    
    async def _extract_medical_metadata(self, content: str) -> Dict[str, Any]:
        """Extract medical document metadata."""
        
        metadata = {}
        
        # Extract medical terms and conditions
        medical_terms = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', content)
        metadata["medical_terms"] = list(set(medical_terms[:20]))  # Unique terms, limited
        
        # Extract study information
        study_patterns = {
            "sample_size": r'(?:n\s*=\s*|N\s*=\s*)(\d+)',
            "p_values": r'(?:p\s*[<>=]\s*)(0\.\d+)',
            "confidence_intervals": r'(?:95%\s*CI|confidence\s+interval)[:\s]*([^,\n]+)'
        }
        
        for key, pattern in study_patterns.items():
            matches = re.findall(pattern, content, re.IGNORECASE)
            metadata[key] = matches[:5]  # Limit results
        
        # Document type detection
        doc_types = {
            "research_paper": ["abstract", "methods", "results", "discussion"],
            "clinical_trial": ["randomized", "controlled", "trial", "intervention"],
            "case_study": ["case report", "case series", "patient"],
            "review": ["systematic review", "meta-analysis", "literature review"]
        }
        
        detected_types = []
        content_lower = content.lower()
        for doc_type, keywords in doc_types.items():
            if any(keyword in content_lower for keyword in keywords):
                detected_types.append(doc_type)
        
        metadata["document_types"] = detected_types
        
        return metadata
    
    async def _extract_financial_metadata(self, content: str) -> Dict[str, Any]:
        """Extract financial document metadata."""
        
        metadata = {}
        
        # Extract financial figures
        financial_patterns = {
            "currency_amounts": r'\$[\d,]+(?:\.\d{2})?(?:\s*(?:million|billion|trillion))?',
            "percentages": r'\d+(?:\.\d+)?%',
            "years": r'\b(?:19|20)\d{2}\b',
            "quarters": r'Q[1-4]\s*(?:19|20)\d{2}'
        }
        
        for key, pattern in financial_patterns.items():
            matches = re.findall(pattern, content, re.IGNORECASE)
            metadata[key] = matches[:10]  # Limit results
        
        # Extract company information
        company_patterns = [
            r'(?:Company|Corporation|Corp|Inc|LLC)[:\s]+([^,\n]+)',
            r'(?:Ticker|Symbol)[:\s]+([A-Z]{1,5})',
            r'(?:Exchange)[:\s]+([^,\n]+)'
        ]
        
        companies = []
        for pattern in company_patterns:
            companies.extend(re.findall(pattern, content, re.IGNORECASE))
        
        metadata["companies"] = [company.strip() for company in companies[:5]]
        
        # Document type detection
        doc_types = {
            "earnings_report": ["earnings", "quarterly", "annual report"],
            "financial_statement": ["balance sheet", "income statement", "cash flow"],
            "analysis_report": ["analysis", "recommendation", "target price"],
            "regulatory_filing": ["10-K", "10-Q", "8-K", "SEC filing"]
        }
        
        detected_types = []
        content_lower = content.lower()
        for doc_type, keywords in doc_types.items():
            if any(keyword in content_lower for keyword in keywords):
                detected_types.append(doc_type)
        
        metadata["document_types"] = detected_types
        
        return metadata
    
    async def _generate_summary(self, content: str, domain: str) -> str:
        """Generate a summary of the document content."""
        
        # Limit content for summary generation
        summary_content = content[:4000] if len(content) > 4000 else content
        
        prompt = f"""
        Generate a concise summary of the following {domain} document:
        
        Content: {summary_content}
        
        Provide a 2-3 sentence summary highlighting the key points and main purpose of the document.
        """
        
        try:
            summary = await self.llm_service.generate_response(
                prompt=prompt,
                max_tokens=200,
                temperature=0.3
            )
            return summary.strip()
        except Exception:
            return f"Summary generation failed for {domain} document."
    
    def _calculate_hash(self, content: str) -> str:
        """Calculate SHA-256 hash of content for deduplication."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    async def batch_process_documents(
        self,
        file_paths: List[str],
        domain: str = "general",
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """Process multiple documents concurrently."""
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_single(file_path: str):
            async with semaphore:
                return await self.process_document(file_path, domain)
        
        tasks = [process_single(file_path) for file_path in file_paths]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "error": str(result),
                    "file_path": file_paths[i],
                    "processing_timestamp": datetime.now().isoformat()
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats."""
        return self.supported_formats.copy()
    
    def get_chunking_config(self, domain: str) -> Dict[str, Any]:
        """Get chunking configuration for a domain."""
        return self.chunking_configs.get(domain, self.chunking_configs["general"]).copy()