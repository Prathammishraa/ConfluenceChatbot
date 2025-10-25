#!/usr/bin/env python3
"""
Simple test for the WebScraper with a real URL
"""
import logging
import sys
import os

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.web_scraper import WebScraper
from services.document_processor import DocumentProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_web_scraper():
    """Test the web scraper with the Dependency Track documentation URL"""
    
    # Test URL
    url = "https://docs.dependencytrack.org/getting-started/deploy-docker/"
    
    logger.info("=" * 80)
    logger.info("Testing WebScraper")
    logger.info("=" * 80)
    
    try:
        # Initialize scraper
        scraper = WebScraper()
        
        # Fetch the page
        logger.info(f"\n1. Fetching URL: {url}")
        page = scraper.fetch_page(url)
        
        if page:
            logger.info(f"✅ Successfully fetched page!")
            logger.info(f"   Title: {page['title']}")
            logger.info(f"   URL: {page['url']}")
            logger.info(f"   Content length: {len(page['content'])} characters")
            logger.info(f"   Content preview (first 500 chars):")
            print("-" * 80)
            print(page['content'][:500])
            print("-" * 80)
            
            # Test document processing
            logger.info("\n2. Processing page into chunks...")
            processor = DocumentProcessor(chunk_size=500, chunk_overlap=50)
            documents = processor.process_web_pages([page])
            
            logger.info(f"✅ Created {len(documents)} document chunks")
            if documents:
                logger.info(f"\n   First chunk preview:")
                print("-" * 80)
                print(documents[0].page_content[:300])
                print("-" * 80)
                logger.info(f"\n   Metadata: {documents[0].metadata}")
            
            logger.info("\n" + "=" * 80)
            logger.info("✅ TEST PASSED - Web scraper is working!")
            logger.info("=" * 80)
            return True
        else:
            logger.error("❌ Failed to fetch page")
            return False
            
    except Exception as e:
        logger.error(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_web_scraper()
    sys.exit(0 if success else 1)
