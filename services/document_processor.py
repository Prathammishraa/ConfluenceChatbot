"""
Document Processor Service
Chunks text and prepares documents for embedding
"""
import logging
from typing import List, Dict, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Processes documents for RAG pipeline"""
    
    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        separators: Optional[List[str]] = None
    ):
        """
        Initialize document processor
        
        Args:
            chunk_size: Target size for each text chunk (in characters)
            chunk_overlap: Number of characters to overlap between chunks
            separators: List of separator strings for splitting (default: ["\n\n", "\n", " ", ""])
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        if separators is None:
            separators = ["\n\n", "\n", ". ", " ", ""]
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators,
            length_function=len
        )
        
        logger.info(f"📄 Document processor initialized (chunk_size={chunk_size}, overlap={chunk_overlap})")
    
    def process_confluence_pages(self, pages: List[Dict]) -> List[Document]:
        """
        Process web pages into LangChain documents
        (Renamed for backward compatibility, now handles generic web pages)
        
        Args:
            pages: List of page dictionaries from WebScraper
            
        Returns:
            List of LangChain Document objects with chunked content
        """
        return self.process_web_pages(pages)
    
    def process_web_pages(self, pages: List[Dict]) -> List[Document]:
        """
        Process web pages into LangChain documents
        
        Args:
            pages: List of page dictionaries from WebScraper
            
        Returns:
            List of LangChain Document objects with chunked content
        """
        all_documents = []
        
        for page in pages:
            try:
                # Extract page data
                page_id = page.get('id', 'unknown')
                title = page.get('title', 'Untitled')
                content = page.get('content', '')
                url = page.get('url', '')
                page_type = page.get('type', 'web_page')
                
                # Handle legacy  fields if present
                space_key = page.get('space_key', None)
                last_modified = page.get('last_modified', 'unknown')
                
                if not content or not content.strip():
                    logger.warning(f"⚠️ Skipping empty page: {title}")
                    continue
                
                # Create full text with title
                full_text = f"# {title}\n\n{content}"
                
                # Split into chunks
                chunks = self.text_splitter.split_text(full_text)
                
                # Create Document objects for each chunk
                for idx, chunk in enumerate(chunks):
                    metadata = {
                        'source': url,
                        'title': title,
                        'page_id': page_id,
                        'chunk_index': idx,
                        'total_chunks': len(chunks),
                        'type': page_type
                    }
                    
                    # Add optional fields if present
                    if space_key:
                        metadata['space_key'] = space_key
                    if last_modified != 'unknown':
                        metadata['last_modified'] = last_modified
                    
                    doc = Document(
                        page_content=chunk,
                        metadata=metadata
                    )
                    all_documents.append(doc)
                
                logger.info(f"  ✅ Processed: {title} → {len(chunks)} chunks")
                
            except Exception as e:
                logger.error(f"❌ Failed to process page {page.get('title', 'unknown')}: {e}")
                continue
        
        logger.info(f"📦 Total documents created: {len(all_documents)}")
        return all_documents
    
    def chunk_text(self, text: str, metadata: Optional[Dict] = None) -> List[Document]:
        """
        Chunk raw text into documents
        
        Args:
            text: Raw text to chunk
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of Document objects
        """
        if metadata is None:
            metadata = {}
        
        chunks = self.text_splitter.split_text(text)
        
        documents = []
        for idx, chunk in enumerate(chunks):
            doc = Document(
                page_content=chunk,
                metadata={
                    **metadata,
                    'chunk_index': idx,
                    'total_chunks': len(chunks)
                }
            )
            documents.append(doc)
        
        return documents
    
    def get_stats(self, documents: List[Document]) -> Dict:
        """
        Get statistics about processed documents
        
        Args:
            documents: List of Document objects
            
        Returns:
            Dictionary with statistics
        """
        total_chunks = len(documents)
        
        # Count unique sources
        sources = set()
        space_keys = set()
        
        for doc in documents:
            if 'source' in doc.metadata:
                sources.add(doc.metadata['source'])
            if 'space_key' in doc.metadata:
                space_keys.add(doc.metadata['space_key'])
        
        # Calculate average chunk size
        avg_chunk_size = sum(len(doc.page_content) for doc in documents) / total_chunks if total_chunks > 0 else 0
        
        stats = {
            'total_chunks': total_chunks,
            'unique_pages': len(sources),
            'unique_spaces': len(space_keys),
            'avg_chunk_size': round(avg_chunk_size, 2),
            'chunk_size_config': self.chunk_size,
            'chunk_overlap_config': self.chunk_overlap
        }
        
        logger.info(f"📊 Document Stats: {stats}")
        return stats
