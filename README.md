# RAG Web Scraper Chatbot

[![Python Version](https://img.shields.io/badge/python-3.9+-blue.svg)](https://python.org)
[![Node.js Version](https://img.shields.io/badge/node.js-18+-green.svg)](https://nodejs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14+-black.svg)](https://nextjs.org)

A production-ready RAG (Retrieval-Augmented Generation) chatbot that scrapes web pages and provides intelligent answers using local LLMs. Built with FastAPI backend, Next.js frontend, FAISS vector search, and Ollama for language modeling.

## 🚀 Features

- **🌐 Generic Web Scraping**: Scrape any public web page (no Confluence dependency)
- **🤖 Local LLM Integration**: Ollama with llama3.2:3b for privacy-focused AI responses
- **🔍 Vector Search**: FAISS for fast semantic document retrieval
- **🔐 User Authentication**: Secure JWT-based login with PostgreSQL
- **💬 Chat History**: Persistent conversation tracking
- **⚡ Modern UI**: Next.js + React + TypeScript frontend
- **📊 Source Attribution**: See which documents were used to generate answers

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│         Next.js Frontend (Port 3000)            │
│  React + TypeScript + TailwindCSS              │
└─────────────────────────────────────────────────┘
                    │
                    ▼ HTTP/REST
┌─────────────────────────────────────────────────┐
│       FastAPI Backend (Port 8000)               │
│  • User Auth  • Chat API  • Web Scraping       │
└─────────────────────────────────────────────────┘
        │              │              │
        ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ PostgreSQL  │ │   FAISS     │ │   Ollama    │
│  Database   │ │ Vector DB   │ │ llama3.2:3b │
└─────────────┘ └─────────────┘ └─────────────┘
```

## 📋 Prerequisites

- **Python 3.9+**
- **Node.js 18+**
- **PostgreSQL** (for user authentication & chat history)
- **Ollama** (for local LLM inference)

## 🚀 Quick Start

### 1. Install Dependencies

**Backend:**
```bash
pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
npm install
```

### 2. Configure Environment

Create `.env` file in the project root:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=chatbotDB
DB_USER=postgres
DB_PASSWORD=your_password
```

### 3. Start Ollama

```bash
ollama pull llama3.2:3b
ollama serve
```

### 4. Start the Application

**Option A - Use Startup Script (Recommended):**
```bash
start.bat
```

**Option B - Manual Start:**

Terminal 1 (Backend):
```bash
python backend.py
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### 5. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://127.0.0.1:8000
- **API Docs**: http://127.0.0.1:8000/docs

### 6. Login

Default credentials (create via API or use existing user):
- Username: `admin`
- Password: Your configured password

## 💡 Usage

### Adding Web Pages

1. **Via Config Page (UI)**:
   - Navigate to http://localhost:3000/config
   - Enter the web URL you want to scrape
   - Click "Add Link"
   - Click "Reindex All" to process the pages

2. **Via API**:
   ```bash
   curl -X POST http://127.0.0.1:8000/admin/add-link \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Dependency Track Docker Guide",
       "url": "https://docs.dependencytrack.org/getting-started/deploy-docker/",
       "username": null,
       "password": null,
       "space_key": null
     }'
   ```

### Chatting

1. Login to http://localhost:3000
2. Type your question in the chat interface
3. Get AI-powered answers with source citations
4. View conversation history in the sidebar

## 🔧 Technical Stack

### Backend
- **FastAPI** - Modern Python web framework
- **psycopg2** - PostgreSQL database adapter
- **requests + BeautifulSoup4** - Web scraping
- **langchain-community** - RAG framework
- **sentence-transformers** - Text embeddings
- **faiss-cpu** - Vector similarity search
- **Ollama** - Local LLM inference

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe JavaScript
- **TailwindCSS** - Utility-first CSS
- **React Hooks** - Modern React patterns

### Database & Storage
- **PostgreSQL** - User auth & chat history
- **FAISS** - Vector index storage

## 📁 Project Structure

```
chatbot/
├── backend.py                 # FastAPI server & RAG logic
├── requirements.txt           # Python dependencies
├── .env                       # Environment configuration
│
├── frontend/                  # Next.js application
│   ├── src/
│   │   ├── app/              # Next.js pages
│   │   │   ├── page.tsx      # Chat interface
│   │   │   ├── config/       # Configuration page
│   │   │   └── layout.tsx    # App layout
│   │   ├── components/       # React components
│   │   │   ├── chat/         # Chat interface
│   │   │   ├── auth/         # Login form
│   │   │   └── ui/           # UI components
│   │   ├── hooks/            # Custom React hooks
│   │   ├── lib/              # API client
│   │   └── types/            # TypeScript types
│   ├── package.json
│   └── tsconfig.json
│
├── services/                  # Backend services
│   ├── web_scraper.py        # Generic web scraper
│   ├── document_processor.py # Text chunking
│   ├── vectorstore_builder.py # FAISS management
│   └── rag_service.py        # RAG orchestration
│
├── faiss_index/              # Vector database files
│   └── index.faiss
│
├── docs/                     # Documentation
│   └── SYSTEM_ARCHITECTURE.md
│
└── start.bat                 # Windows startup script
```

## 🧪 Testing

```bash
# Test web scraper
python test_web_scraper_simple.py

# Test RAG components
python test_rag_components.py

# Test database authentication
python test_db_auth.py
```

## 🔐 Security

- JWT-based authentication
- Password hashing (implement bcrypt in production)
- SQL injection protection via parameterized queries
- CORS configuration for frontend-backend communication

## 📊 Configuration

### Database Configuration (`.env`)
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=chatbotDB
DB_USER=postgres
DB_PASSWORD=your_password
```

### Ollama Models
Ensure Ollama is running with at least one model:
```bash
ollama pull llama3.2:3b
ollama list
```

### Embedding Model
Default: `sentence-transformers/all-MiniLM-L6-v2`
- Automatically downloaded on first run
- Cached locally for offline use

## 🚀 Deployment

### Production Considerations

1. **Environment Variables**: Use secure environment variable management
2. **Database**: Use managed PostgreSQL (AWS RDS, Azure Database, etc.)
3. **HTTPS**: Enable SSL/TLS for production
4. **Password Hashing**: Implement proper bcrypt hashing
5. **Rate Limiting**: Add API rate limiting
6. **Monitoring**: Add logging and monitoring tools

## 🐛 Troubleshooting

### Backend won't start
- Check if PostgreSQL is running
- Verify database credentials in `.env`
- Ensure Ollama is running: `ollama serve`

### Frontend can't connect
- Ensure backend is running on port 8000
- Check CORS settings in `backend.py`
- Verify API endpoint in `frontend/src/lib/api.ts`

### Web scraping fails
- Check internet connectivity
- Some websites block scrapers (check robots.txt)
- Try using authentication if required

## 📝 API Documentation

Interactive API docs available at:
- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.
