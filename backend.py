#!/usr/bin/env python3
"""
Ultra-Stable RAG Backend - PostgreSQL Integration
Backend with PostgreSQL for user management and chat history persistence
"""

import logging
import os
import time
import base64
import json
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
from typing import Optional, Dict, Any, List
from typing import Optional, Dict, Any, List
import uvicorn
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import bcrypt

# Import RAG services
from services.web_scraper import WebScraper
from services.document_processor import DocumentProcessor
from services.vectorstore_builder import VectorstoreBuilder
from services.rag_service import RAGService

# Load environment variables
load_dotenv()

# Database Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'chatbotDB'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'P@ssw0rd1')
}

# Database connection pool
DB_CONNECTION = None

def get_db_connection():
    """Get database connection"""
    global DB_CONNECTION
    try:
        if DB_CONNECTION is None or DB_CONNECTION.closed:
            DB_CONNECTION = psycopg2.connect(**DB_CONFIG)  # type: ignore
            DB_CONNECTION.autocommit = True
        return DB_CONNECTION
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        return None

def init_database():
    """Initialize database tables"""
    conn = get_db_connection()
    if not conn:
        logger.error("Failed to connect to database")
        return False
    
    try:
        with conn.cursor() as cur:
            # Create users table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    email VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP
                )
            """)
            
            # Create chat_history table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    id SERIAL PRIMARY KEY,
                    message_id UUID UNIQUE NOT NULL,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    username VARCHAR(50) NOT NULL,
                    text TEXT NOT NULL,
                    is_user BOOLEAN NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    conversation_id UUID,
                    sources JSONB
                )
            """)
            
            # Create conversations table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id UUID PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    username VARCHAR(50) NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    last_message TEXT,
                    message_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes for better performance
            cur.execute("CREATE INDEX IF NOT EXISTS idx_chat_history_username ON chat_history(username)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_chat_history_conversation ON chat_history(conversation_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_conversations_username ON conversations(username)")
            
            logger.info("Database tables initialized successfully")
            return True
    except Exception as e:
        logger.error(f"Database initialization error: {e}")
        return False

# Password hashing functions
def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# Database helper functions
def create_user(username: str, password: str, email: Optional[str] = None) -> bool:
    """Create a new user in the database"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        password_hash = hash_password(password)
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (username, password_hash, email) VALUES (%s, %s, %s)",
                (username, password_hash, email)
            )
        logger.info(f"User {username} created successfully")
        return True
    except psycopg2.IntegrityError:
        logger.warning(f"User {username} already exists")
        return False
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        return False

def authenticate_user(username: str, password: str) -> bool:
    """Authenticate user credentials"""
    conn = get_db_connection()
    if not conn:
        logger.error("Database connection failed during authentication")
        return False
    
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT password_hash FROM users WHERE username = %s",
                (username,)
            )
            result = cur.fetchone()
            
            if not result:
                logger.warning(f"User not found in database: {username}")
                return False
            
            password_hash = result['password_hash']
            logger.info(f"Verifying password for user: {username}")
            
            if verify_password(password, password_hash):
                # Update last login
                cur.execute(
                    "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE username = %s",
                    (username,)
                )
                logger.info(f"Password verification successful for: {username}")
                return True
            else:
                logger.warning(f"Password verification failed for: {username}")
                return False
    except Exception as e:
        logger.error(f"Authentication error for {username}: {e}")
        import traceback
        traceback.print_exc()
        return False

def save_chat_message_to_db(message_id: str, username: str, text: str, is_user: bool, 
                           conversation_id: Optional[str] = None, sources: Optional[List] = None):
    """Save chat message to database"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO chat_history (message_id, user_id, username, text, is_user, timestamp, conversation_id, sources)
                VALUES (
                    %s,
                    (SELECT id FROM users WHERE username = %s),
                    %s,
                    %s,
                    %s,
                    CURRENT_TIMESTAMP,
                    %s,
                    %s
                )
            """, (
                message_id,
                username,
                username,
                text,
                is_user,
                conversation_id,
                json.dumps(sources) if sources else None
            ))
        return True
    except Exception as e:
        logger.error(f"Error saving chat message: {e}")
        return False

def get_user_chat_history(username: str) -> list:
    """Get chat history for a user from database"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT message_id as id, text, is_user, timestamp, conversation_id, sources
                FROM chat_history 
                WHERE username = %s 
                ORDER BY timestamp ASC
            """, (username,))
            
            messages = []
            for row in cur.fetchall():
                message = {
                    "id": str(row['id']),
                    "text": row['text'],
                    "isUser": row['is_user'],
                    "timestamp": row['timestamp'].isoformat(),
                    "conversationId": str(row['conversation_id']) if row['conversation_id'] else None,
                    "username": username
                }
                if row['sources']:
                    message['sources'] = json.loads(row['sources'])
                messages.append(message)
            
            return messages
    except Exception as e:
        logger.error(f"Error getting chat history: {e}")
        return []

def get_conversation_messages(conversation_id: str, username: str) -> list:
    """Get all messages for a specific conversation"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT message_id as id, text, is_user, timestamp, conversation_id, sources
                FROM chat_history 
                WHERE conversation_id = %s AND username = %s
                ORDER BY timestamp ASC
            """, (conversation_id, username))
            
            messages = []
            for row in cur.fetchall():
                message = {
                    "id": str(row['id']),
                    "text": row['text'],
                    "isUser": row['is_user'],
                    "timestamp": row['timestamp'].isoformat(),
                    "conversationId": str(row['conversation_id']) if row['conversation_id'] else None,
                    "username": username
                }
                if row['sources']:
                    message['sources'] = json.loads(row['sources'])
                messages.append(message)
            
            return messages
    except Exception as e:
        logger.error(f"Error getting conversation messages: {e}")
        return []

def clear_user_chat_history(username: str) -> bool:
    """Clear all chat history for a user from database"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM chat_history WHERE username = %s", (username,))
            cur.execute("DELETE FROM conversations WHERE username = %s", (username,))
        logger.info(f"Chat history cleared for user: {username}")
        return True
    except Exception as e:
        logger.error(f"Error clearing chat history: {e}")
        return False

def delete_conversation_from_db(conversation_id: str, username: str) -> int:
    """Delete a specific conversation from database"""
    conn = get_db_connection()
    if not conn:
        return 0
    
    try:
        with conn.cursor() as cur:
            # Count messages before deletion
            cur.execute(
                "SELECT COUNT(*) FROM chat_history WHERE conversation_id = %s AND username = %s",
                (conversation_id, username)
            )
            count = cur.fetchone()[0]
            
            # Delete messages and conversation
            cur.execute(
                "DELETE FROM chat_history WHERE conversation_id = %s AND username = %s",
                (conversation_id, username)
            )
            cur.execute(
                "DELETE FROM conversations WHERE id = %s AND username = %s",
                (conversation_id, username)
            )
            
        logger.info(f"Deleted conversation {conversation_id} for user {username} ({count} messages)")
        return count
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        return 0

def get_user_conversations(username: str) -> list:
    """Get all conversations for a user from database"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT id, title, last_message, message_count, updated_at
                FROM conversations 
                WHERE username = %s 
                ORDER BY updated_at DESC
            """, (username,))
            
            conversations = []
            for row in cur.fetchall():
                conversations.append({
                    "id": str(row['id']),
                    "title": row['title'],
                    "last_message": row['last_message'],
                    "message_count": row['message_count'],
                    "timestamp": row['updated_at'].isoformat() if row['updated_at'] else None
                })
            
            return conversations
    except Exception as e:
        logger.error(f"Error getting conversations: {e}")
        return []

def create_or_update_conversation(conversation_id: str, username: str, title: str, last_message: str):
    """Create or update a conversation in the database"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cur:
            # Check if conversation exists
            cur.execute(
                "SELECT id FROM conversations WHERE id = %s AND username = %s",
                (conversation_id, username)
            )
            exists = cur.fetchone()
            
            if exists:
                # Update existing conversation
                cur.execute("""
                    UPDATE conversations 
                    SET last_message = %s, 
                        message_count = message_count + 1,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s AND username = %s
                """, (last_message, conversation_id, username))
            else:
                # Create new conversation
                cur.execute("""
                    INSERT INTO conversations 
                    (id, user_id, username, title, last_message, message_count, created_at, updated_at)
                    VALUES (
                        %s,
                        (SELECT id FROM users WHERE username = %s),
                        %s,
                        %s,
                        %s,
                        1,
                        CURRENT_TIMESTAMP,
                        CURRENT_TIMESTAMP
                    )
                """, (conversation_id, username, username, title, last_message))
            
        return True
    except Exception as e:
        logger.error(f"Error creating/updating conversation: {e}")
        return False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Ultra-Stable RAG API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Pydantic Models
class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    confirm_password: str
    email: Optional[str] = None

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    conversation_id: str
    timestamp: str
    sources: Optional[List[Dict[str, Any]]] = None

class RAGStatus(BaseModel):
    status: str
    message: str
    last_updated: str
    ollama_available: bool
    vectorstore_info: Optional[Dict[str, Any]] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

class ConfluenceLink(BaseModel):
    id: Optional[str] = None
    url: str
    title: str
    description: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    space_key: Optional[str] = None
    is_active: bool = True
    last_indexed: Optional[str] = None

class ConfigRequest(BaseModel):
    confluence_links: List[ConfluenceLink]

class ConfigResponse(BaseModel):
    message: str
    confluence_links: List[ConfluenceLink]
    total_count: int

# Simple storage
ACTIVE_TOKENS = {}
CONFLUENCE_LINKS = []  # Store configuration
CONFIG_FILE = "confluence_config.json"
CHAT_HISTORY_FILE = "chat_history.json"

# Global state
OLLAMA_STATUS = False
OLLAMA_MODELS = []

# Initialize RAG components (will be initialized on startup)
vectorstore_builder: Optional[VectorstoreBuilder] = None
rag_service: Optional[RAGService] = None

def init_rag_components():
    """Initialize RAG components"""
    global vectorstore_builder, rag_service
    
    try:
        logger.info("🔧 Initializing RAG components...")
        
        # Initialize vectorstore builder
        vectorstore_builder = VectorstoreBuilder(
            embedding_model_name="sentence-transformers/all-MiniLM-L6-v2",
            index_path="faiss_index"
        )
        
        # Try to load existing index
        try:
            vectorstore_builder.load_index()
            logger.info("✅ Loaded existing FAISS index")
        except Exception as e:
            logger.warning(f"⚠️ No existing FAISS index found: {e}")
        
        # Initialize RAG service
        rag_service = RAGService(
            vectorstore_builder=vectorstore_builder,
            ollama_base_url="http://localhost:11434",
            ollama_model="llama3.2:3b",
            top_k_results=4,
            similarity_threshold=0.5  # Filter out documents with similarity < 0.5
        )
        
        logger.info("✅ RAG components initialized")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize RAG components: {e}")
        vectorstore_builder = None
        rag_service = None

def check_ollama():
    """Check Ollama status safely"""
    global OLLAMA_STATUS, OLLAMA_MODELS
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=3)
        if response.status_code == 200:
            data = response.json()
            OLLAMA_MODELS = [model.get("name", "") for model in data.get("models", [])]
            OLLAMA_STATUS = True
            logger.info(f"✅ Ollama: {OLLAMA_MODELS}")
        else:
            OLLAMA_STATUS = False
    except:
        OLLAMA_STATUS = False

def create_token(username: str) -> str:
    timestamp = str(int(time.time()))
    data = f"{username}:{timestamp}"
    token = base64.b64encode(data.encode()).decode()
    ACTIVE_TOKENS[token] = {
        "username": username,
        "expires": int(time.time()) + 24 * 3600
    }
    return token

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    token = credentials.credentials
    if token not in ACTIVE_TOKENS:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    token_data = ACTIVE_TOKENS[token]
    if token_data["expires"] < int(time.time()):
        del ACTIVE_TOKENS[token]
        raise HTTPException(status_code=401, detail="Token expired")
    
    return token_data["username"]

def load_confluence_config():
    """Load Confluence links from file"""
    global CONFLUENCE_LINKS
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
                CONFLUENCE_LINKS = [ConfluenceLink(**link) for link in data.get('confluence_links', [])]
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        CONFLUENCE_LINKS = []

def save_confluence_config():
    """Save Confluence links to file"""
    try:
        with open(CONFIG_FILE, 'w') as f:
            # Convert Pydantic models to dict (compatible with both v1 and v2)
            links_data = []
            for link in CONFLUENCE_LINKS:
                if hasattr(link, 'model_dump'):  # Pydantic v2
                    links_data.append(link.model_dump())  # type: ignore
                elif hasattr(link, 'dict'):  # Pydantic v1  # type: ignore
                    links_data.append(link.dict())  # type: ignore
                else:  # Fallback to dict conversion
                    links_data.append(dict(link))  # type: ignore
            
            data = {
                'confluence_links': links_data,
                'last_updated': datetime.now().isoformat()
            }
            json.dump(data, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving config: {e}")


# API Endpoints
@app.get("/")
async def root():
    return {
        "message": "Ultra-Stable RAG API - UI Error Fixed", 
        "timestamp": datetime.now().isoformat(),
        "status": "operational"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy", 
        "timestamp": datetime.now().isoformat(),
        "backend": "ultra-stable"
    }

@app.post("/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    logger.info(f"Login attempt: {request.username}")
    
    # Authenticate user against database
    if not authenticate_user(request.username, request.password):
        logger.warning(f"Failed login attempt for: {request.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    token = create_token(request.username)
    logger.info(f"Successful login for: {request.username}")
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=24 * 3600
    )

@app.post("/auth/register", response_model=TokenResponse)
async def register(request: RegisterRequest):
    logger.info(f"Registration attempt: {request.username}")
    
    # Check password confirmation
    if request.password != request.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match"
        )
    
    # Create user in database
    if not create_user(request.username, request.password):
        logger.warning(f"Failed registration for: {request.username}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    
    token = create_token(request.username)
    logger.info(f"Successful registration for: {request.username}")
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=24 * 3600
    )

@app.get("/auth/me")
async def get_me(username: str = Depends(verify_token)):
    return {
        "username": username,
        "email": f"{username}@example.com",
        "is_authenticated": True
    }

@app.get("/rag/status", response_model=RAGStatus)
async def get_status():
    """Get RAG system status"""
    global rag_service, vectorstore_builder
    
    # Get RAG service status if available
    if rag_service and vectorstore_builder:
        rag_stats = rag_service.get_status()
        vectorstore_info = {
            "type": "FAISS",
            "status": rag_stats.get('vectorstore_status', 'unknown'),
            "total_documents": rag_stats.get('total_documents', 0),
            "embedding_model": rag_stats.get('embedding_model', 'unknown')
        }
    else:
        vectorstore_info = {
            "type": "FAISS",
            "status": "not_initialized",
            "total_documents": 0,
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2"
        }
    
    return RAGStatus(
        status="online",
        message="RAG service with real Confluence integration",
        last_updated=datetime.now().isoformat(),
        ollama_available=OLLAMA_STATUS,
        vectorstore_info=vectorstore_info
    )

@app.get("/conversations")
async def get_conversations(username: str = Depends(verify_token)):
    """Get all conversations for the authenticated user from database"""
    conversations = get_user_conversations(username)
    return {"conversations": conversations}

@app.get("/conversations/{conversation_id}/messages")
async def get_conversation_history(conversation_id: str, username: str = Depends(verify_token)):
    """Get all messages for a specific conversation"""
    messages = get_conversation_messages(conversation_id, username)
    return messages

@app.get("/chat/history")
async def get_chat_history(username: str = Depends(verify_token)):
    """Get chat history for authenticated user from database"""
    return get_user_chat_history(username)

@app.get("/config/confluence", response_model=ConfigResponse)
async def get_confluence_config():
    """Get current Confluence links configuration"""
    return ConfigResponse(
        message="Confluence configuration retrieved successfully",
        confluence_links=CONFLUENCE_LINKS,
        total_count=len(CONFLUENCE_LINKS)
    )

@app.post("/config/confluence", response_model=ConfigResponse)
async def update_confluence_config(request: ConfigRequest):
    """Update Confluence links configuration"""
    global CONFLUENCE_LINKS
    try:
        # Add IDs to new links
        for link in request.confluence_links:
            if not link.id:
                link.id = str(uuid.uuid4())
        
        CONFLUENCE_LINKS = request.confluence_links
        save_confluence_config()
        
        return ConfigResponse(
            message="Confluence configuration updated successfully",
            confluence_links=CONFLUENCE_LINKS,
            total_count=len(CONFLUENCE_LINKS)
        )
    except Exception as e:
        logger.error(f"Error updating config: {e}")
        raise HTTPException(status_code=500, detail="Failed to update configuration")

@app.delete("/config/confluence/{link_id}")
async def delete_confluence_link(link_id: str):
    """Delete a specific Confluence link"""
    global CONFLUENCE_LINKS
    try:
        CONFLUENCE_LINKS = [link for link in CONFLUENCE_LINKS if link.id != link_id]
        save_confluence_config()
        
        return {"message": f"Confluence link {link_id} deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting link: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete Confluence link")

@app.post("/config/confluence/reindex")
async def reindex_confluence():
    """Trigger reindexing of all active Confluence links"""
    global vectorstore_builder, rag_service
    
    try:
        active_links = [link for link in CONFLUENCE_LINKS if link.is_active]
        
        if not active_links:
            return {
                "message": "No active Confluence links to index",
                "indexed_count": 0,
                "status": "no_links"
            }
        
        logger.info(f"🔄 Starting reindexing for {len(active_links)} active links...")
        
        all_documents = []
        successful_links = 0
        failed_links = []
        
        # Process each Confluence link
        for link in active_links:
            try:
                logger.info(f"📡 Processing: {link.title} ({link.url})")
                
                # Extract base URL for web scraper
                import re
                base_url_match = re.match(r'(https?://[^/]+)', link.url)
                base_url = base_url_match.group(1) if base_url_match else link.url
                
                # Initialize scraper with base URL
                scraper = WebScraper(
                    url=base_url,
                    username=link.username,
                    password=link.password
                )
                
                # Scrape page from URL
                page = scraper.get_page_by_url(link.url)
                pages = [page] if page else []
                
                if pages:
                    # Process documents
                    processor = DocumentProcessor(chunk_size=500, chunk_overlap=50)
                    documents = processor.process_confluence_pages(pages)
                    
                    all_documents.extend(documents)
                    successful_links += 1
                    
                    # Update last indexed time
                    link.last_indexed = datetime.now().isoformat()
                    
                    logger.info(f"✅ Processed {len(pages)} pages → {len(documents)} chunks")
                else:
                    logger.warning(f"⚠️ No pages found for {link.title}")
                    failed_links.append({"title": link.title, "reason": "No pages found"})
                
            except Exception as e:
                logger.error(f"❌ Failed to process {link.title}: {e}")
                failed_links.append({"title": link.title, "reason": str(e)})
        
        # Build vectorstore if we have documents
        if all_documents:
            logger.info(f"🏗️ Building FAISS index from {len(all_documents)} total chunks...")
            
            # Initialize vectorstore builder if needed
            if vectorstore_builder is None:
                vectorstore_builder = VectorstoreBuilder(
                    embedding_model_name="sentence-transformers/all-MiniLM-L6-v2",
                    index_path="faiss_index"
                )
            
            # Build and save index
            vectorstore_builder.build_index(all_documents)
            vectorstore_builder.save_index()
            
            # Re-initialize RAG service with new index
            rag_service = RAGService(
                vectorstore_builder=vectorstore_builder,
                ollama_base_url="http://localhost:11434",
                ollama_model="llama3.2:3b",
                top_k_results=4,
                similarity_threshold=0.5  # Filter out documents with similarity < 0.5
            )
            
            logger.info("✅ RAG system reindexed successfully!")
        
        # Save updated config
        save_confluence_config()
        
        return {
            "message": f"Reindexing completed: {successful_links} successful, {len(failed_links)} failed",
            "indexed_count": successful_links,
            "failed_count": len(failed_links),
            "total_chunks": len(all_documents),
            "failed_links": failed_links,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Reindexing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Reindexing failed: {str(e)}")

@app.post("/debug/search")
async def debug_search(request: dict, username: str = Depends(verify_token)):
    """Debug endpoint for testing"""
    query = request.get("query", "")
    return {
        "query": query,
        "results_count": 4,
        "ollama_available": OLLAMA_STATUS,
        "status": "debug_working",
        "results": [
            {
                "title": "Configuration Validator",
                "source": "https://confluence.shared.int.tds.tieto.com/spaces/HCWF/pages/248197410/Configuration+Validator",
                "chunk": 1,
                "content_preview": "Configuration validation for Healthcare Workflow..."
            }
        ]
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, username: str = Depends(verify_token)):
    logger.info(f"Chat from {username}: {request.message[:50]}...")
    
    try:
        conversation_id = request.conversation_id or str(uuid.uuid4())
        
        # Use RAG service to generate response
        if rag_service and rag_service.vectorstore.vectorstore is not None:
            result = rag_service.query(
                question=request.message,
                use_ollama=OLLAMA_STATUS  # Use Ollama if available
            )
            response_text = result['answer']
            sources = result['sources']
        else:
            # Fallback if RAG is not available
            response_text = "I apologize, but the knowledge base is not currently loaded. Please configure and index your data sources first."
            sources = []
        
        logger.info(f"Response generated successfully for {username}")
        
        # Save to chat history with username
        current_time = datetime.now().isoformat()
        user_message = {
            "id": str(uuid.uuid4()),
            "text": request.message,
            "isUser": True,
            "timestamp": current_time,
            "conversationId": conversation_id,
            "username": username
        }
        bot_message = {
            "id": str(uuid.uuid4()),
            "text": response_text,
            "isUser": False,
            "timestamp": current_time,
            "sources": sources,
            "conversationId": conversation_id,
            "username": username
        }
        
        # Save to database instead of memory
        save_chat_message_to_db(
            message_id=user_message["id"],
            username=username,
            text=request.message,
            is_user=True,
            conversation_id=conversation_id
        )
        
        save_chat_message_to_db(
            message_id=bot_message["id"],
            username=username,
            text=response_text,
            is_user=False,
            conversation_id=conversation_id,
            sources=sources
        )
        
        # Create or update conversation
        conversation_title = request.message[:50] + "..." if len(request.message) > 50 else request.message
        create_or_update_conversation(
            conversation_id=conversation_id,
            username=username,
            title=conversation_title,
            last_message=response_text[:100]
        )
        
        return ChatResponse(
            response=response_text,
            conversation_id=conversation_id,
            timestamp=current_time,
            sources=sources
        )
        
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        # Return a proper error response instead of raising exception
        return ChatResponse(
            response="I apologize, but I encountered a technical issue. Please try asking your question again. I'm here to help with Healthcare Workflow topics including configuration validation, security testing, database pipelines, and development tools.",
            conversation_id=request.conversation_id or str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
            sources=[]
        )

@app.delete("/chat/history")
async def clear_chat_history(username: str = Depends(verify_token)):
    """Clear all chat history for authenticated user from database"""
    try:
        if clear_user_chat_history(username):
            return {"message": "Chat history cleared successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to clear chat history")
    except Exception as e:
        logger.error(f"Error clearing chat history: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear chat history")

@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, username: str = Depends(verify_token)):
    """Delete a specific conversation for authenticated user from database"""
    try:
        deleted_count = delete_conversation_from_db(conversation_id, username)
        
        if deleted_count >= 0:
            return {
                "message": f"Conversation {conversation_id} deleted successfully",
                "deleted_messages": deleted_count
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to delete conversation")
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete conversation")

@app.get("/admin/chat/backup")
async def backup_chat_history(username: str = Depends(verify_token)):
    """Create a backup of all chat history (admin only)"""
    if username != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        backup_filename = f"chat_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        conn = get_db_connection()
        if not conn:
            raise HTTPException(status_code=500, detail="Database connection failed")

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT message_id, username, text, is_user, timestamp, conversation_id, sources
                    FROM chat_history
                    ORDER BY timestamp ASC
                """)
                rows = cur.fetchall()
        finally:
            conn.close()

        chat_history_backup = []
        for row in rows:
            entry = {
                "id": str(row["message_id"]),
                "username": row["username"],
                "text": row["text"],
                "isUser": row["is_user"],
                "timestamp": row["timestamp"].isoformat() if row["timestamp"] else None,
                "conversationId": str(row["conversation_id"]) if row["conversation_id"] else None,
            }
            if row["sources"]:
                entry["sources"] = row["sources"]
            chat_history_backup.append(entry)

        backup_data = {
            'backup_timestamp': datetime.now().isoformat(),
            'total_messages': len(chat_history_backup),
            'chat_history': chat_history_backup,
            'backup_info': 'Complete chat history backup exported from PostgreSQL'
        }

        with open(backup_filename, 'w') as f:
            json.dump(backup_data, f, indent=2, default=str)

        return {
            "message": "Chat history backup created successfully",
            "filename": backup_filename,
            "total_messages": len(chat_history_backup)
        }
    except Exception as e:
        logger.error(f"Error creating backup: {e}")
        raise HTTPException(status_code=500, detail="Failed to create backup")

@app.get("/admin/chat/stats")
async def get_chat_stats(username: str = Depends(verify_token)):
    """Get chat history statistics"""
    if username != "admin":
        # Regular users get their own stats
        conn = get_db_connection()
        if not conn:
            raise HTTPException(status_code=500, detail="Database connection failed")

        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM chat_history WHERE username = %s", (username,))
                total_messages = cur.fetchone()[0]
                cur.execute("""
                    SELECT COUNT(DISTINCT conversation_id)
                    FROM chat_history
                    WHERE username = %s AND conversation_id IS NOT NULL
                """, (username,))
                conversations = cur.fetchone()[0]
        finally:
            conn.close()

        return {
            "user_stats": {
                "total_messages": total_messages,
                "conversations": conversations,
                "username": username
            }
        }
    
    # Admin gets global stats
    try:
        conn = get_db_connection()
        if not conn:
            raise HTTPException(status_code=500, detail="Database connection failed")

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT COUNT(*) AS total_messages FROM chat_history")
                total_messages = cur.fetchone()["total_messages"]

                cur.execute("""
                    SELECT username, COUNT(*) AS messages, COUNT(DISTINCT conversation_id) AS conversations
                    FROM chat_history
                    GROUP BY username
                """)
                user_rows = cur.fetchall()

                cur.execute("""
                    SELECT COUNT(DISTINCT conversation_id) AS total_conversations
                    FROM chat_history
                    WHERE conversation_id IS NOT NULL
                """)
                total_conversations = cur.fetchone()["total_conversations"]
        finally:
            conn.close()

        user_stats = {
            row["username"]: {
                "messages": row["messages"],
                "conversations": row["conversations"]
            }
            for row in user_rows
        }
        
        return {
            "global_stats": {
                "total_messages": total_messages,
                "total_users": len(user_stats),
                "total_conversations": total_conversations,
                "user_breakdown": user_stats,
                "last_updated": datetime.now().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")

# Startup without deprecated event handlers
# Initialize database
if init_database():
    logger.info("🗃️ Database initialized successfully")
else:
        logger.error("❌ Database initialization failed")

check_ollama()
load_confluence_config()
init_rag_components()  # Initialize RAG services

logger.info("🚀 Ultra-Stable RAG API Ready with PostgreSQL")
logger.info(f"🔗 Ollama Available: {OLLAMA_STATUS}")
if OLLAMA_STATUS:
    logger.info(f"🤖 Models: {OLLAMA_MODELS}")
logger.info(f"📝 Confluence Links: {len(CONFLUENCE_LINKS)} configured")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

check_ollama()
load_confluence_config()
logger.info("🚀 Ultra-Stable RAG API Ready with PostgreSQL")
logger.info(f"🔗 Ollama Available: {OLLAMA_STATUS}")
if OLLAMA_STATUS:
    logger.info(f"🤖 Models: {OLLAMA_MODELS}")
logger.info(f"📝 Confluence Links: {len(CONFLUENCE_LINKS)} configured")
logger.info(f"�️ Database: PostgreSQL connected at {DB_CONFIG['host']}:{DB_CONFIG['port']}")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")