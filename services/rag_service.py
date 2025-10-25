"""
RAG Service
Orchestrates retrieval and generation for question answering
"""
import logging
from typing import List, Dict, Optional
import requests
from langchain.schema import Document

logger = logging.getLogger(__name__)


class RAGService:
    """Main RAG orchestration service"""
    
    def __init__(
        self,
        vectorstore_builder,
        ollama_base_url: str = "http://localhost:11434",
        ollama_model: str = "llama3.2:3b",
        top_k_results: int = 4,
        similarity_threshold: float = 0.7
    ):
        """
        Initialize RAG service
        
        Args:
            vectorstore_builder: VectorstoreBuilder instance
            ollama_base_url: Base URL for Ollama API
            ollama_model: Name of Ollama model to use
            top_k_results: Number of documents to retrieve
            similarity_threshold: Minimum similarity score (0-1, higher = more similar)
                                 Documents below this threshold are filtered out
        """
        self.vectorstore = vectorstore_builder
        self.ollama_base_url = ollama_base_url
        self.ollama_model = ollama_model
        self.top_k_results = top_k_results
        self.similarity_threshold = similarity_threshold
        
        logger.info(f"🤖 RAG Service initialized (model={ollama_model}, top_k={top_k_results}, threshold={similarity_threshold})")
    
    def check_ollama(self) -> bool:
        """
        Check if Ollama is available
        
        Returns:
            True if Ollama is running, False otherwise
        """
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except Exception:
            return False
    
    def retrieve_context(self, query: str) -> tuple[List[Document], List[float]]:
        """
        Retrieve relevant documents for a query
        
        Args:
            query: User question
            
        Returns:
            Tuple of (documents, scores)
        """
        try:
            results = self.vectorstore.search(
                query=query,
                k=self.top_k_results
            )
            
            if not results:
                logger.warning(f"⚠️ No documents found for query: {query}")
                return [], []
            
            # Filter results by similarity threshold
            # FAISS returns distance scores (lower = more similar)
            # Convert to similarity: similarity = 1 / (1 + distance)
            filtered_results = []
            for doc, distance in results:
                similarity = 1 / (1 + distance)
                if similarity >= self.similarity_threshold:
                    filtered_results.append((doc, distance))
                else:
                    logger.debug(f"🚫 Filtered out document (similarity={similarity:.3f} < {self.similarity_threshold})")
            
            if not filtered_results:
                logger.warning(f"⚠️ No documents met similarity threshold {self.similarity_threshold} for query: {query}")
                return [], []
            
            documents = [doc for doc, score in filtered_results]
            scores = [score for doc, score in filtered_results]
            
            logger.info(f"📚 Retrieved {len(documents)} documents (filtered from {len(results)} total)")
            return documents, scores
            
        except Exception as e:
            logger.error(f"❌ Retrieval failed: {e}")
            return [], []
    
    def format_context(self, documents: List[Document]) -> str:
        """
        Format retrieved documents into context string
        
        Args:
            documents: List of retrieved Document objects
            
        Returns:
            Formatted context string
        """
        if not documents:
            return "No relevant information found in the knowledge base."
        
        context_parts = []
        
        for idx, doc in enumerate(documents, 1):
            title = doc.metadata.get('title', 'Unknown')
            content = doc.page_content
            
            context_parts.append(f"[Document {idx}: {title}]\n{content}")
        
        return "\n\n".join(context_parts)
    
    def generate_response(
        self,
        query: str,
        context: str,
        use_ollama: bool = True
    ) -> str:
        """
        Generate response using LLM
        
        Args:
            query: User question
            context: Retrieved context
            use_ollama: Whether to use Ollama or fallback to template
            
        Returns:
            Generated response
        """
        if use_ollama and self.check_ollama():
            return self._generate_with_ollama(query, context)
        else:
            return self._generate_fallback(query, context)
    
    def _generate_with_ollama(self, query: str, context: str) -> str:
        """
        Generate response using Ollama
        
        Args:
            query: User question
            context: Retrieved context
            
        Returns:
            Generated response from Ollama
        """
        try:
            # Create prompt
            prompt = f"""You are a helpful assistant answering questions based on web documentation.

Use ONLY the following context to answer the question. If the answer is not clearly stated in the context below, respond with "I don't have enough information in the available documentation to answer this question."

Do not use your general knowledge or make assumptions beyond what is explicitly stated in the context.

Context:
{context}

Question: {query}

Answer:"""
            
            # Call Ollama API
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "num_predict": 300  # Reduced for faster response
                    }
                },
                timeout=60  # Increased timeout to 60 seconds
            )
            
            if response.status_code == 200:
                result = response.json()
                answer = result.get('response', '').strip()
                logger.info(f"✅ Generated response with Ollama")
                return answer
            else:
                logger.warning(f"⚠️ Ollama returned status {response.status_code}")
                return self._generate_fallback(query, context)
                
        except Exception as e:
            logger.error(f"❌ Ollama generation failed: {e}")
            return self._generate_fallback(query, context)
    
    def _generate_fallback(self, query: str, context: str) -> str:
        """
        Generate fallback response without LLM
        
        Args:
            query: User question
            context: Retrieved context
            
        Returns:
            Template-based response with context
        """
        return f"""Based on the Healthcare Workflow documentation, here's what I found:

{context}

---
**Note**: This response is based on retrieved documentation. For more detailed information, please refer to the source documents."""
    
    def query(
        self,
        question: str,
        use_ollama: bool = True
    ) -> Dict:
        """
        Main RAG query method
        
        Args:
            question: User question
            use_ollama: Whether to use Ollama for generation
            
        Returns:
            Dictionary with answer and metadata
        """
        logger.info(f"🔍 Processing query: {question}")
        
        # Step 1: Retrieve relevant documents
        documents, scores = self.retrieve_context(question)
        
        if not documents:
            return {
                'answer': "I couldn't find relevant information in the knowledge base to answer your question. This question appears to be outside the scope of the available documentation.",
                'sources': [],
                'num_sources': 0,
                'confidence': 0.0,
                'out_of_context': True
            }
        
        # Step 2: Format context
        context = self.format_context(documents)
        
        # Step 3: Generate response
        answer = self.generate_response(question, context, use_ollama)
        
        # Step 4: Extract sources
        sources = []
        for doc in documents:
            source_info = {
                'title': doc.metadata.get('title', 'Unknown'),
                'url': doc.metadata.get('source', ''),
                'space_key': doc.metadata.get('space_key', ''),
                'last_modified': doc.metadata.get('last_modified', '')
            }
            # Deduplicate sources by URL
            if source_info['url'] and source_info not in sources:
                sources.append(source_info)
        
        # Calculate average confidence (convert distance to similarity)
        avg_score = sum(scores) / len(scores) if scores else 0
        confidence = 1 / (1 + avg_score)  # Convert distance to similarity score
        
        result = {
            'answer': answer,
            'sources': sources,
            'num_sources': len(sources),
            'confidence': round(confidence, 3),
            'retrieved_chunks': len(documents),
            'out_of_context': False  # Documents were found and passed threshold
        }
        
        logger.info(f"✅ Query completed (sources={len(sources)}, confidence={result['confidence']})")
        return result
    
    def get_status(self) -> Dict:
        """
        Get RAG service status
        
        Returns:
            Status dictionary
        """
        ollama_available = self.check_ollama()
        vectorstore_stats = self.vectorstore.get_stats()
        
        return {
            'ollama_available': ollama_available,
            'ollama_model': self.ollama_model,
            'vectorstore_status': vectorstore_stats.get('status', 'unknown'),
            'total_documents': vectorstore_stats.get('total_vectors', 0),
            'embedding_model': self.vectorstore.embedding_model_name,
            'top_k_retrieval': self.top_k_results,
            'similarity_threshold': self.similarity_threshold
        }
