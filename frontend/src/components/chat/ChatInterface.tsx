'use client';

import React, { useState, useRef, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { apiService } from '@/lib/api';
import { LoadingSpinner, LoadingDots } from '@/components/ui/LoadingSpinner';
import { ChatMessage } from '@/types';
import toast from 'react-hot-toast';

interface Message {
  id: string;
  text: string;
  isUser: boolean;
  timestamp: Date;
  sources?: any[];
  conversationId?: string;
}

interface Conversation {
  id: string;
  title: string;
  last_message: string;
  timestamp: string;
  message_count: number;
}

interface Source {
  title: string;
  url: string;
  chunk: number;
}

export function ChatInterface() {
  const { user, logout } = useAuth();
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      text: 'Hello! I\'m your RAG-powered assistant with access to Specific documentation.',
      isUser: false,
      timestamp: new Date(),
    }
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [ragStatus, setRagStatus] = useState<any>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [currentConversationTitle, setCurrentConversationTitle] = useState<string | null>(null);
  const [showSources, setShowSources] = useState<{[key: string]: boolean}>({});
  const [showDebug, setShowDebug] = useState(false);
  const [debugQuery, setDebugQuery] = useState('');
  const [debugResults, setDebugResults] = useState<any>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Check RAG status on component mount
    checkRagStatus();
    loadConversations();
  }, []);

  const checkRagStatus = async () => {
    try {
      const status = await apiService.getRagStatus();
      setRagStatus(status);
    } catch (error) {
      console.error('Failed to check RAG status:', error);
    }
  };

  const loadConversations = async () => {
    try {
      const response = await apiService.getConversations();
      setConversations(response.conversations || []);
    } catch (error) {
      console.error('Failed to load conversations:', error);
    }
  };

  const startNewChat = () => {
    setCurrentConversationId(null);
    setCurrentConversationTitle(null);
    setMessages([
      {
        id: '1',
        text: 'Hello! I\'m your RAG-powered assistant with access to Healthcare Workflow documentation. Ask me about configuration validation, security testing, database pipelines, or common tools.',
        isUser: false,
        timestamp: new Date(),
      }
    ]);
    setShowSources({});
  };

  const selectConversation = async (conversationId: string) => {
    try {
      setCurrentConversationId(conversationId);
      const conversation = conversations.find(c => c.id === conversationId);
      setCurrentConversationTitle(conversation?.title || null);
      
      // Load conversation messages from API
      setIsLoading(true);
      const conversationMessages = await apiService.getConversationMessages(conversationId);
      
      // Transform messages to match the Message interface
      const formattedMessages = conversationMessages.map((msg: any) => ({
        id: msg.id,
        text: msg.text,
        isUser: msg.isUser,
        timestamp: new Date(msg.timestamp),
        sources: msg.sources,
        conversationId: msg.conversationId
      }));
      
      setMessages(formattedMessages);
      setIsLoading(false);
    } catch (error) {
      console.error('Failed to load conversation:', error);
      toast.error('Failed to load conversation messages');
      setIsLoading(false);
    }
  };

  const deleteConversation = async (conversationId: string) => {
    try {
      await apiService.deleteConversation(conversationId);
      setConversations(prev => prev.filter(c => c.id !== conversationId));
      if (currentConversationId === conversationId) {
        startNewChat();
      }
      toast.success('Conversation deleted');
    } catch (error) {
      console.error('Failed to delete conversation:', error);
      toast.error('Failed to delete conversation');
    }
  };

  const clearAllChatHistory = async () => {
    try {
      await apiService.clearChatHistory();
      setMessages([{
        id: '1',
        text: 'Hello! I\'m your RAG-powered assistant with access to Specific documentation.',
        isUser: false,
        timestamp: new Date(),
      }]);
      setConversations([]);
      setCurrentConversationId(null);
      setCurrentConversationTitle(null);
      toast.success('All chat history cleared');
    } catch (error) {
      console.error('Failed to clear chat history:', error);
      toast.error('Failed to clear chat history');
    }
  };

  const toggleSources = (messageId: string) => {
    setShowSources(prev => ({
      ...prev,
      [messageId]: !prev[messageId]
    }));
  };

  const handleDebugSearch = async () => {
    if (!debugQuery.trim()) return;
    
    try {
      const response = await fetch('/api/debug/search', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ query: debugQuery, k: 4 })
      });
      
      if (response.ok) {
        const results = await response.json();
        setDebugResults(results);
      } else {
        toast.error('Debug search failed');
      }
    } catch (error) {
      console.error('Debug search error:', error);
      toast.error('Debug search failed');
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMessage.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      text: inputMessage,
      isUser: true,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const response = await apiService.sendMessage(inputMessage);
      
      const botMessage: Message = {
        id: (Date.now() + 1).toString(),
        text: response.response,
        isUser: false,
        timestamp: new Date(response.timestamp),
        sources: response.sources,
      };

      setMessages(prev => [...prev, botMessage]);
    } catch (error: any) {
      console.error('Failed to send message:', error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        text: 'Sorry, I encountered an error processing your request. Please try again.',
        isUser: false,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await logout();
      toast.success('Logged out successfully');
    } catch (error) {
      console.error('Logout error:', error);
    }
  };

  return (
    <div className="min-h-screen bg-dark-900 flex">
      {/* Sidebar */}
      <div className={`${sidebarOpen ? 'w-80' : 'w-0'} transition-all duration-300 overflow-hidden bg-dark-800 border-r border-dark-700 flex flex-col`}>
        <div className="p-4 border-b border-dark-700">
          <h2 className="text-lg font-semibold text-white mb-4">💬	
Kushak</h2>
          <div className="space-y-2">
            <button
              onClick={startNewChat}
              className="w-full btn-primary flex items-center justify-center space-x-2"
            >
              <span>➕</span>
              <span>New Chat</span>
            </button>
            {conversations.length > 0 && (
              <button
                onClick={clearAllChatHistory}
                className="w-full btn-secondary flex items-center justify-center space-x-2 text-sm"
              >
                <span>🗑️</span>
                <span>Clear All</span>
              </button>
            )}
          </div>
        </div>
        
        <div className="flex-1 overflow-y-auto p-4">
          <h3 className="text-sm font-medium text-dark-300 mb-3">Previous Conversations</h3>
          {conversations.length > 0 ? (
            <div className="space-y-2">
              {conversations.map((conv) => (
                <div key={conv.id} className="flex items-center space-x-2">
                  <button
                    onClick={() => selectConversation(conv.id)}
                    className={`flex-1 text-left p-2 rounded text-sm hover:bg-dark-700 transition-colors ${
                      currentConversationId === conv.id ? 'bg-dark-600' : ''
                    }`}
                  >
                    <div className="text-white truncate">{conv.title}</div>
                    <div className="text-xs text-dark-400">
                      {conv.message_count} messages • {new Date(conv.timestamp).toLocaleDateString()}
                    </div>
                  </button>
                  <button
                    onClick={() => deleteConversation(conv.id)}
                    className="p-1 text-dark-400 hover:text-red-400 transition-colors"
                  >
                    🗑️
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-dark-400 text-sm italic">No previous chats found</p>
          )}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <header className="bg-dark-800 border-b border-dark-700 px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="text-dark-300 hover:text-white transition-colors"
              >
                {sidebarOpen ? '◀️' : '▶️'}
              </button>
              <div className="text-2xl">🤖</div>
              <div>
                <h1 className="text-xl font-bold text-white">
                  {currentConversationTitle || 'New Chat Session'}
                </h1>
                <div className="flex items-center space-x-4 text-sm">
                  <span className={`flex items-center space-x-1 ${ragStatus?.status === 'online' ? 'text-green-400' : 'text-red-400'}`}>
                    <span>{ragStatus?.status === 'online' ? '🟢' : '🔴'}</span>
                    <span>RAG Service {ragStatus?.status === 'online' ? 'Online' : 'Offline'}</span>
                  </span>
                  {ragStatus?.vectorstore_info && (
                    <span className="text-dark-300">
                      📚 {ragStatus.vectorstore_info.indexed_documents} docs indexed
                    </span>
                  )}
                </div>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              <button
                onClick={() => window.open('/config', '_blank')}
                className="text-dark-300 hover:text-white transition-colors text-sm flex items-center space-x-1"
                title="RAG Configuration"
              >
                <span>⚙️</span>
                <span>Config</span>
              </button>
              <button
                onClick={() => setShowDebug(!showDebug)}
                className="text-dark-300 hover:text-white transition-colors text-sm"
              >
                🔍 Debug
              </button>
              <span className="text-dark-300">Welcome, {user?.username}</span>
              <button
                onClick={handleLogout}
                className="btn-ghost text-sm"
              >
                Logout
              </button>
            </div>
          </div>
        </header>

        {/* Debug Panel */}
        {showDebug && (
          <div className="bg-dark-700 border-b border-dark-600 p-4">
            <h3 className="text-white font-medium mb-3">🔍 Debug Info</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <p className="text-sm text-dark-300">Vectorstore Type: {ragStatus?.vectorstore_info?.type || 'Unknown'}</p>
                <p className="text-sm text-dark-300">Indexed Documents: {ragStatus?.vectorstore_info?.indexed_documents || 0}</p>
                <p className="text-sm text-dark-300">Embedding Model: {ragStatus?.vectorstore_info?.embedding_model || 'Unknown'}</p>
              </div>
              <div>
                <p className="text-sm text-dark-300">Ollama Available: {ragStatus?.ollama_available ? 'Yes' : 'No'}</p>
                <p className="text-sm text-dark-300">Status: {ragStatus?.status || 'Unknown'}</p>
              </div>
            </div>
            
            <div className="flex space-x-2 mb-3">
              <input
                type="text"
                value={debugQuery}
                onChange={(e) => setDebugQuery(e.target.value)}
                placeholder="Test search query..."
                className="input flex-1"
              />
              <button
                onClick={handleDebugSearch}
                className="btn-secondary"
              >
                Test Search
              </button>
            </div>
            
            {debugResults && (
              <div className="bg-dark-800 rounded p-3">
                <h4 className="text-white text-sm font-medium mb-2">
                  Search Results ({debugResults.results_count} found):
                </h4>
                <div className="space-y-2">
                  {debugResults.results?.map((result: any, index: number) => (
                    <div key={index} className="text-xs text-dark-300 border-l-2 border-blue-500 pl-2">
                      <div className="font-medium">{result.title}</div>
                      <div className="text-dark-400">Chunk {result.chunk}: {result.content_preview}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Chat Messages */}
        <div className="flex-1 overflow-hidden flex flex-col">
          <div className="flex-1 overflow-y-auto p-6 space-y-4 scrollbar-thin">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`message ${message.isUser ? 'message-user' : 'message-bot'}`}
              >
                <div className={`message-bubble ${message.isUser ? 'message-bubble-user' : 'message-bubble-bot'}`}>
                  <p className="text-sm whitespace-pre-wrap">{message.text}</p>
                  
                  {message.sources && message.sources.length > 0 && !message.isUser && (
                    <div className="mt-3">
                      <button
                        onClick={() => toggleSources(message.id)}
                        className="flex items-center space-x-2 text-xs text-blue-400 hover:text-blue-300 transition-colors"
                      >
                        <span>{showSources[message.id] ? '📄' : '📚'}</span>
                        <span>{showSources[message.id] ? 'Hide Sources' : 'Show Sources'}</span>
                      </button>
                      
                      {showSources[message.id] && (
                        <div className="mt-2 p-2 bg-dark-700 rounded border-l-2 border-blue-500">
                          <h4 className="text-xs font-medium text-white mb-2">📚 Retrieved Sources:</h4>
                          {message.sources.map((source: Source, index: number) => (
                            <div key={index} className="mb-2 text-xs">
                              <div className="font-medium text-blue-400">{index + 1}. {source.title}</div>
                              <div className="text-dark-300">
                                🔗 <a href={source.url} target="_blank" rel="noopener noreferrer" className="hover:text-blue-400">
                                  {source.url}
                                </a>
                              </div>
                              <div className="text-dark-400">📄 Chunk: {source.chunk}</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                  
                  <div className="text-xs text-dark-400 mt-2">
                    {message.timestamp.toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
            
            {isLoading && (
              <div className="message message-bot">
                <div className="message-bubble message-bubble-bot">
                  <div className="flex items-center space-x-2">
                    <LoadingDots />
                    <span className="text-sm text-dark-300">Searching documents and generating response...</span>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="bg-dark-800 border-t border-dark-700 p-4">
            <form onSubmit={handleSendMessage} className="flex space-x-4">
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                placeholder="Ready to help..."
                className="input flex-1"
                disabled={isLoading}
                autoFocus
              />
              <button
                type="submit"
                disabled={isLoading || !inputMessage.trim()}
                className="btn-primary px-6"
              >
                {isLoading ? (
                  <LoadingSpinner size="sm" />
                ) : (
                  'Send'
                )}
              </button>
            </form>
            
            <div className="mt-2 text-xs text-dark-400 text-center">
              Powered by RAG + LLaMA 3.2 • Type your question above
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}