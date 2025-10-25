"""
Test RAG Implementation
Quick test to verify RAG components work correctly
"""
import sys
import logging
from services.confluence_scraper import ConfluenceScraper
from services.document_processor import DocumentProcessor
from services.vectorstore_builder import VectorstoreBuilder
from services.rag_service import RAGService

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_components():
    """Test RAG components individually"""
    
    print("\n" + "="*70)
    print("🧪 Testing RAG Components")
    print("="*70 + "\n")
    
    # Test 1: Mock Confluence scraping
    print("1️⃣ Testing Document Processing...")
    try:
        # Create mock pages (simulating Confluence pages)
        mock_pages = [
            {
                'id': '123',
                'title': 'Test Configuration Guide',
                'content': '''This is a test configuration guide for the RAG system.
                
                The RAG system uses embeddings to find relevant information.
                Configuration is stored in JSON files.
                The system supports multiple Confluence spaces.''',
                'url': 'http://test.confluence.com/page1',
                'space_key': 'TEST',
                'last_modified': '2025-01-01'
            },
            {
                'id': '456',
                'title': 'Security Best Practices',
                'content': '''Security is critical for healthcare applications.
                
                Always use HTTPS for data transmission.
                Enable authentication for all endpoints.
                Follow HIPAA compliance guidelines.''',
                'url': 'http://test.confluence.com/page2',
                'space_key': 'TEST',
                'last_modified': '2025-01-01'
            }
        ]
        
        processor = DocumentProcessor(chunk_size=200, chunk_overlap=20)
        documents = processor.process_confluence_pages(mock_pages)
        
        print(f"✅ Processed {len(mock_pages)} pages into {len(documents)} chunks")
        stats = processor.get_stats(documents)
        print(f"   Average chunk size: {stats['avg_chunk_size']} characters")
        
    except Exception as e:
        print(f"❌ Document processing failed: {e}")
        return False
    
    # Test 2: Vectorstore building
    print("\n2️⃣ Testing Vectorstore Builder...")
    try:
        builder = VectorstoreBuilder(
            embedding_model_name="sentence-transformers/all-MiniLM-L6-v2",
            index_path="test_faiss_index"
        )
        
        print("   Building FAISS index...")
        vectorstore = builder.build_index(documents)
        
        print(f"✅ FAISS index built successfully")
        stats = builder.get_stats()
        print(f"   Total vectors: {stats['total_vectors']}")
        
        # Save index
        builder.save_index()
        print("✅ Index saved to disk")
        
    except Exception as e:
        print(f"❌ Vectorstore building failed: {e}")
        return False
    
    # Test 3: RAG Service
    print("\n3️⃣ Testing RAG Service...")
    try:
        rag = RAGService(
            vectorstore_builder=builder,
            ollama_base_url="http://localhost:11434",
            ollama_model="llama3.2:3b",
            top_k_results=2
        )
        
        # Test query
        test_query = "How do I configure the RAG system?"
        print(f"   Query: '{test_query}'")
        
        result = rag.query(test_query, use_ollama=False)  # Don't require Ollama for test
        
        print(f"✅ RAG query successful")
        print(f"   Sources found: {result['num_sources']}")
        print(f"   Confidence: {result['confidence']}")
        print(f"   Answer preview: {result['answer'][:150]}...")
        
    except Exception as e:
        print(f"❌ RAG service failed: {e}")
        return False
    
    # Cleanup
    print("\n4️⃣ Cleaning up test index...")
    try:
        builder.delete_index("test_faiss_index")
        print("✅ Test index deleted")
    except Exception as e:
        print(f"⚠️ Cleanup warning: {e}")
    
    print("\n" + "="*70)
    print("✅ All RAG components working correctly!")
    print("="*70 + "\n")
    
    return True

if __name__ == "__main__":
    success = test_components()
    sys.exit(0 if success else 1)
