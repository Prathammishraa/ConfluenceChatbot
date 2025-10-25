# RAG Web Scraper Chatbot - Project Structure

## 📁 Core Files

### Backend
- **backend.py** - Main FastAPI server with RAG integration
- **requirements.txt** - Python dependencies
- **.env** - Environment configuration (DB credentials, etc.)

### Frontend
- **frontend/** - Next.js React application
  - `src/app/` - Next.js app router pages
  - `src/components/` - React components (ChatInterface, LoginForm, etc.)
  - `src/hooks/` - Custom React hooks (useAuth)
  - `src/lib/` - API client and utilities
  - `src/styles/` - Global CSS styles
  - `src/types/` - TypeScript type definitions

### Services
- **services/web_scraper.py** - Generic web scraper (fetches any URL)
- **services/document_processor.py** - Text chunking and document processing
- **services/vectorstore_builder.py** - FAISS vector index management
- **services/rag_service.py** - RAG query orchestration with Ollama

### Data Storage
- **faiss_index/** - Vector database index files
- **confluence_config.json** - Configured web links/URLs

### Documentation
- **README.md** - Project overview and setup guide
- **WEB_SCRAPER_MIGRATION.md** - Web scraper migration guide
- **PROJECT_STRUCTURE.md** - This file - clean project structure
- **docs/SYSTEM_ARCHITECTURE.md** - System architecture documentation

### Scripts
- **start.bat** - Windows batch file to start both backend and frontend
- **add_url.ps1** - PowerShell script to add URLs to the chatbot
- **test_web_scraper_simple.py** - Test script for web scraper
- **test_rag_components.py** - Test script for RAG components
- **test_db_auth.py** - Test script for database authentication

## 🎯 Key Features

✅ **Generic Web Scraping** - Scrape any public webpage (no Confluence dependency)
✅ **RAG with Ollama** - Local LLM integration for intelligent responses
✅ **FAISS Vector Search** - Fast semantic search over documents
✅ **PostgreSQL** - User authentication and chat history persistence
✅ **Next.js Frontend** - Modern React UI with TypeScript
✅ **User Authentication** - Secure login with JWT tokens
✅ **Chat History** - Conversation management and history

## 🚀 Quick Start

1. **Start the application**:
   ```bash
   start.bat
   ```

2. **Access the chatbot**:
   - Frontend: http://localhost:3000
   - Backend API: http://127.0.0.1:8000

3. **Add web URLs**:
   - Use the Config page in the UI
   - Or run: `.\add_url.ps1`

4. **Index documents**:
   - Click "Reindex All" in the Config page

## 📝 Configuration

### Database (PostgreSQL)
Configure in `.env`:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=chatbotDB
DB_USER=postgres
DB_PASSWORD=your_password
```

### Ollama
Ensure Ollama is running on http://localhost:11434 with models:
- llama3.2:3b (or any other model)

## 🧹 Clean Project Structure

All unnecessary Confluence-specific files have been removed:
- ❌ Removed: Confluence test files
- ❌ Removed: Cookie export scripts
- ❌ Removed: Outdated documentation
- ❌ Removed: Unused helper scripts
- ✅ Clean codebase focused on generic web scraping

## 🔧 Development

### Run Tests
```bash
python test_web_scraper_simple.py
python test_rag_components.py
python test_db_auth.py
```

### Add New URLs
```powershell
.\add_url.ps1
```

### Check Backend Status
Visit: http://127.0.0.1:8000/rag/status

---

**Updated:** October 25, 2025
**Status:** Production Ready ✅
