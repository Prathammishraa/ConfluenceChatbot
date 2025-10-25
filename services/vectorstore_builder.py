"""
Vectorstore Builder Service
Generates embeddings and builds FAISS index
"""
import logging
import os
from typing import List, Optional
from langchain.schema import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

logger = logging.getLogger(__name__)


class VectorstoreBuilder:
    """Builds and manages FAISS vectorstore"""
    
    def __init__(
        self,
        embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        index_path: str = "faiss_index"
    ):
        """
        Initialize vectorstore builder
        
        Args:
            embedding_model_name: Name of HuggingFace embedding model
            index_path: Path to save/load FAISS index
        """
        self.embedding_model_name = embedding_model_name
        self.index_path = index_path
        
        logger.info(f"🔧 Initializing embedding model: {embedding_model_name}")
        
        try:
            # Initialize embeddings
            self.embeddings = HuggingFaceEmbeddings(
                model_name=embedding_model_name,
                model_kwargs={'device': 'cpu'},  # Use CPU for compatibility
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info(f"✅ Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"❌ Failed to load embedding model: {e}")
            raise
        
        self.vectorstore: Optional[FAISS] = None
    
    def build_index(self, documents: List[Document]) -> FAISS:
        """
        Build FAISS index from documents
        
        Args:
            documents: List of LangChain Document objects
            
        Returns:
            FAISS vectorstore
        """
        if not documents:
            raise ValueError("Cannot build index from empty document list")
        
        logger.info(f"🏗️ Building FAISS index from {len(documents)} documents...")
        
        try:
            # Create vectorstore from documents
            self.vectorstore = FAISS.from_documents(
                documents=documents,
                embedding=self.embeddings
            )
            
            logger.info(f"✅ FAISS index built successfully with {len(documents)} documents")
            return self.vectorstore
            
        except Exception as e:
            logger.error(f"❌ Failed to build FAISS index: {e}")
            raise
    
    def save_index(self, path: Optional[str] = None):
        """
        Save FAISS index to disk
        
        Args:
            path: Optional custom path (uses self.index_path if not provided)
        """
        if self.vectorstore is None:
            raise ValueError("No vectorstore to save. Build index first.")
        
        save_path = path or self.index_path
        
        try:
            # Create directory if it doesn't exist
            os.makedirs(save_path, exist_ok=True)
            
            # Save vectorstore
            self.vectorstore.save_local(save_path)
            
            logger.info(f"💾 FAISS index saved to: {save_path}")
            
        except Exception as e:
            logger.error(f"❌ Failed to save FAISS index: {e}")
            raise
    
    def load_index(self, path: Optional[str] = None) -> FAISS:
        """
        Load FAISS index from disk
        
        Args:
            path: Optional custom path (uses self.index_path if not provided)
            
        Returns:
            Loaded FAISS vectorstore
        """
        load_path = path or self.index_path
        
        try:
            if not os.path.exists(load_path):
                raise FileNotFoundError(f"FAISS index not found at: {load_path}")
            
            # Load vectorstore
            self.vectorstore = FAISS.load_local(
                folder_path=load_path,
                embeddings=self.embeddings,
                allow_dangerous_deserialization=True  # Required for FAISS
            )
            
            logger.info(f"📂 FAISS index loaded from: {load_path}")
            return self.vectorstore
            
        except Exception as e:
            logger.error(f"❌ Failed to load FAISS index: {e}")
            raise
    
    def add_documents(self, documents: List[Document]):
        """
        Add new documents to existing vectorstore
        
        Args:
            documents: List of new Document objects to add
        """
        if self.vectorstore is None:
            raise ValueError("No vectorstore loaded. Build or load index first.")
        
        if not documents:
            logger.warning("⚠️ No documents provided to add")
            return
        
        try:
            self.vectorstore.add_documents(documents)
            logger.info(f"✅ Added {len(documents)} documents to vectorstore")
            
        except Exception as e:
            logger.error(f"❌ Failed to add documents: {e}")
            raise
    
    def search(
        self,
        query: str,
        k: int = 4,
        score_threshold: Optional[float] = None
    ) -> List[tuple]:
        """
        Search vectorstore for similar documents
        
        Args:
            query: Search query
            k: Number of results to return
            score_threshold: Optional minimum similarity score (0-1)
            
        Returns:
            List of (Document, score) tuples
        """
        if self.vectorstore is None:
            raise ValueError("No vectorstore loaded. Build or load index first.")
        
        try:
            # Search with scores
            results = self.vectorstore.similarity_search_with_score(
                query=query,
                k=k
            )
            
            # Filter by score threshold if provided
            if score_threshold is not None:
                # Note: FAISS returns distance, lower is better
                # Convert to similarity: similarity = 1 / (1 + distance)
                results = [
                    (doc, score) for doc, score in results
                    if (1 / (1 + score)) >= score_threshold
                ]
            
            logger.info(f"🔍 Found {len(results)} results for query: {query[:50]}...")
            return results
            
        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            return []
    
    def get_stats(self) -> dict:
        """
        Get statistics about the vectorstore
        
        Returns:
            Dictionary with vectorstore statistics
        """
        if self.vectorstore is None:
            return {
                'status': 'not_loaded',
                'embedding_model': self.embedding_model_name,
                'index_path': self.index_path
            }
        
        try:
            # Get number of documents
            index_size = self.vectorstore.index.ntotal
            
            return {
                'status': 'loaded',
                'total_vectors': index_size,
                'embedding_model': self.embedding_model_name,
                'index_path': self.index_path,
                'embedding_dimension': self.embeddings.client.get_sentence_embedding_dimension()
            }
        except Exception as e:
            logger.error(f"❌ Failed to get stats: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def delete_index(self, path: Optional[str] = None):
        """
        Delete FAISS index from disk
        
        Args:
            path: Optional custom path (uses self.index_path if not provided)
        """
        delete_path = path or self.index_path
        
        try:
            if os.path.exists(delete_path):
                import shutil
                shutil.rmtree(delete_path)
                logger.info(f"🗑️ FAISS index deleted from: {delete_path}")
            else:
                logger.warning(f"⚠️ No index found at: {delete_path}")
            
            self.vectorstore = None
            
        except Exception as e:
            logger.error(f"❌ Failed to delete index: {e}")
            raise
