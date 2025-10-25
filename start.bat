@echo off
echo Starting RAG Chatbot Application...
echo.

echo Starting Backend...
start "RAG Backend" cmd /k "cd /d %~dp0 && python backend.py"

timeout /t 3 >nul

echo Starting Frontend...
start "RAG Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo Both services are starting...
echo Backend: http://127.0.0.1:8000
echo Frontend: http://localhost:3000
echo.
echo Press any key to exit...
pause >nul