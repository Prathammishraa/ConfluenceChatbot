"""
Web Scraper Service
Fetches content from web pages using HTTP requests
"""
import logging
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re

logger = logging.getLogger(__name__)


class WebScraper:
    """Scrapes content from web pages"""
    
    def __init__(self, url: str = None, username: Optional[str] = None, password: Optional[str] = None):
        """
        Initialize Web scraper
        
        Args:
            url: Base URL (optional, for backward compatibility)
            username: Username for basic auth (optional)
            password: Password for basic auth (optional)
        """
        self.base_url = url
        self.username = username
        self.password = password
        self.session = requests.Session()
        
        # Set up authentication if provided
        if username and password:
            self.session.auth = (username, password)
            logger.info(f"✅ Web scraper initialized with authentication")
        else:
            logger.info(f"✅ Web scraper initialized (no authentication)")
        
        # Set a user agent to avoid being blocked
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def clean_html(self, html_content: str) -> str:
        """
        Clean HTML content and extract text
        
        Args:
            html_content: Raw HTML string
            
        Returns:
            Cleaned text content
        """
        if not html_content:
            return ""
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get text
        text = soup.get_text()
        
        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def fetch_page(self, url: str) -> Optional[Dict]:
        """
        Fetch a web page by URL
        
        Args:
            url: URL of the page to fetch
            
        Returns:
            Dictionary with page metadata and content
        """
        try:
            logger.info(f"🌐 Fetching: {url}")
            
            # Fetch the page
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try to extract title
            title = None
            if soup.title:
                title = soup.title.string.strip()
            elif soup.h1:
                title = soup.h1.get_text().strip()
            else:
                title = urlparse(url).path.split('/')[-1] or 'Untitled'
            
            # Extract main content
            # Try to find main content area (common patterns)
            main_content = None
            for selector in ['main', 'article', '.content', '#content', '.main-content', 'body']:
                main_content = soup.select_one(selector)
                if main_content:
                    break
            
            if not main_content:
                main_content = soup.body if soup.body else soup
            
            # Clean and extract text
            text_content = self.clean_html(str(main_content))
            
            if not text_content or len(text_content.strip()) < 100:
                logger.warning(f"⚠️ Very little content extracted from {url}")
            
            return {
                'id': url,
                'title': title,
                'url': url,
                'content': text_content,
                'type': 'web_page'
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Failed to fetch {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Error processing {url}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def get_page_by_url(self, url: str) -> Optional[Dict]:
        """
        Fetch a single page by URL (compatibility method)
        
        Args:
            url: URL of the page to fetch
            
        Returns:
            Dictionary with page metadata and content
        """
        return self.fetch_page(url)
    
    def get_all_pages_from_space(self, space_key: str = None, limit: int = 100) -> List[Dict]:
        """
        Placeholder for space scraping (not applicable for generic web scraping)
        Returns empty list for compatibility
        
        Args:
            space_key: Not used for web scraping
            limit: Not used for web scraping
            
        Returns:
            Empty list
        """
        logger.warning("⚠️ Space scraping not supported for generic web pages")
        return []
    
    def fetch_multiple_urls(self, urls: List[str]) -> List[Dict]:
        """
        Fetch multiple URLs
        
        Args:
            urls: List of URLs to fetch
            
        Returns:
            List of page dictionaries with metadata and content
        """
        pages_data = []
        
        for idx, url in enumerate(urls, 1):
            logger.info(f"� [{idx}/{len(urls)}] Fetching: {url}")
            page_data = self.fetch_page(url)
            if page_data:
                pages_data.append(page_data)
        
        logger.info(f"✅ Successfully fetched {len(pages_data)}/{len(urls)} pages")
        return pages_data
    
    def search_pages(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search placeholder (not applicable for generic web scraping)
        Returns empty list for compatibility
        
        Args:
            query: Search query string
            limit: Maximum number of results
            
        Returns:
            Empty list
        """
        logger.warning("⚠️ Search not supported for generic web pages")
        return []
