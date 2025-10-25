#!/bin/bash
# Installation script for Next.js frontend

echo "🚀 Installing Next.js RAG Chatbot Frontend..."

# Change to frontend directory
cd frontend

# Install Node.js dependencies
echo "📦 Installing dependencies..."
npm install

# Check if installation was successful
if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed successfully!"
    
    # Create .env.local file
    echo "📝 Creating environment configuration..."
    cat > .env.local << EOL
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
NODE_ENV=development
EOL
    
    echo "🎯 Setup complete!"
    echo ""
    echo "To start the development server:"
    echo "  cd frontend"
    echo "  npm run dev"
    echo ""
    echo "The frontend will be available at: http://localhost:3000"
    echo "Make sure the FastAPI backend is running on: http://127.0.0.1:8000"
    
else
    echo "❌ Installation failed!"
    exit 1
fi