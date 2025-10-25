"use client"

import { useState, useEffect } from 'react'
import { Plus, Trash2, Save, RefreshCw, ExternalLink } from 'lucide-react'
import { useRouter } from 'next/navigation'

interface ConfluenceLink {
  id?: string
  url: string
  title: string
  description?: string
  username?: string
  password?: string
  space_key?: string
  is_active: boolean
  last_indexed?: string
}

export default function ConfigPage() {
  const [confluenceLinks, setConfluenceLinks] = useState<ConfluenceLink[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [reindexing, setReindexing] = useState(false)
  const [message, setMessage] = useState('')
  const router = useRouter()

  // Load configuration on component mount
  useEffect(() => {
    loadConfiguration()
  }, [])

  // Test function to check API connectivity
  const testConnection = async () => {
    try {
      console.log('Testing connection to backend...')
      const response = await fetch('http://127.0.0.1:8000/config/confluence', {
        headers: {
          'Content-Type': 'application/json'
        }
      })
      console.log('Test response status:', response.status)
      const data = await response.json()
      console.log('Test response data:', data)
      showMessage(`Connection test successful. Found ${data.total_count} links.`)
    } catch (error) {
      console.error('Connection test failed:', error)
      showMessage("Connection test failed", true)
    }
  }

  const showMessage = (msg: string, isError = false) => {
    setMessage(msg)
    setTimeout(() => setMessage(''), 5000)
  }

  const loadConfiguration = async () => {
    try {
      console.log('Loading configuration...')
      const response = await fetch('http://127.0.0.1:8000/config/confluence', {
        headers: {
          'Content-Type': 'application/json'
        }
      })

      console.log('Load response status:', response.status)
      if (response.ok) {
        const data = await response.json()
        console.log('Load response data:', data)
        console.log('Setting confluence links:', data.confluence_links || [])
        setConfluenceLinks(data.confluence_links || [])
        showMessage("Configuration loaded successfully")
      } else {
        throw new Error('Failed to load configuration')
      }
    } catch (error) {
      console.error('Error loading configuration:', error)
      showMessage("Failed to load configuration", true)
    } finally {
      setLoading(false)
    }
  }

  const saveConfiguration = async () => {
    setSaving(true)
    try {
      const response = await fetch('http://127.0.0.1:8000/config/confluence', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          confluence_links: confluenceLinks
        })
      })

      if (response.ok) {
        const data = await response.json()
        showMessage(data.message || "Configuration saved successfully")
        setConfluenceLinks(data.confluence_links || confluenceLinks)
      } else {
        throw new Error('Failed to save configuration')
      }
    } catch (error) {
      console.error('Error saving configuration:', error)
      showMessage("Failed to save configuration", true)
    } finally {
      setSaving(false)
    }
  }

  const addNewLink = () => {
    const newLink: ConfluenceLink = {
      url: '',
      title: '',
      description: '',
      username: '',
      password: '',
      space_key: '',
      is_active: true
    }
    setConfluenceLinks([...confluenceLinks, newLink])
  }

  const updateLink = (index: number, field: keyof ConfluenceLink, value: string | boolean) => {
    const updatedLinks = [...confluenceLinks]
    updatedLinks[index] = { ...updatedLinks[index], [field]: value }
    setConfluenceLinks(updatedLinks)
  }

  const removeLink = async (index: number) => {
    const linkToRemove = confluenceLinks[index]
    console.log('Attempting to delete link:', linkToRemove)
    
    // If the link has an ID, delete it from the backend
    if (linkToRemove.id) {
      try {
        console.log(`Making DELETE request to: http://127.0.0.1:8000/config/confluence/${linkToRemove.id}`)
        const response = await fetch(`http://127.0.0.1:8000/config/confluence/${linkToRemove.id}`, {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json'
          }
        })

        console.log('Delete response status:', response.status)
        if (response.ok) {
          const data = await response.json()
          console.log('Delete response data:', data)
          showMessage(data.message || "Link deleted successfully")
        } else {
          const errorText = await response.text()
          console.error('Delete request failed:', response.status, errorText)
          throw new Error('Failed to delete link from backend')
        }
      } catch (error) {
        console.error('Error deleting link:', error)
        showMessage("Failed to delete link", true)
        return // Don't remove from local state if backend deletion failed
      }
    }
    
    // Remove from local state
    console.log('Removing link from local state, index:', index)
    const updatedLinks = confluenceLinks.filter((_, i) => i !== index)
    setConfluenceLinks(updatedLinks)
    console.log('Updated links:', updatedLinks)
  }

  const reindexAll = async () => {
    setReindexing(true)
    try {
      const response = await fetch('http://127.0.0.1:8000/config/confluence/reindex', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        }
      })

      if (response.ok) {
        const data = await response.json()
        showMessage(data.message || "Documents are being reindexed")
        // Reload configuration to see updated timestamps
        loadConfiguration()
      } else {
        throw new Error('Failed to start reindexing')
      }
    } catch (error) {
      console.error('Error starting reindexing:', error)
      showMessage("Failed to start reindexing", true)
    } finally {
      setReindexing(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-6">
        <div className="max-w-4xl mx-auto">
          <div className="flex items-center justify-center h-64">
            <RefreshCw className="h-8 w-8 animate-spin text-blue-600" />
            <span className="ml-2 text-gray-600">Loading configuration...</span>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-4xl mx-auto space-y-6">
        
        {/* Header */}
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">RAG Configuration</h1>
              <p className="text-gray-600 mt-2">
                Manage Confluence links for document indexing and retrieval
              </p>
            </div>
            <div className="flex gap-2">
              <button 
                onClick={() => router.push('/')}
                className="flex items-center px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
              >
                ← Back to Chat
              </button>
              <button 
                onClick={testConnection}
                className="flex items-center px-4 py-2 border border-yellow-300 rounded-md text-sm font-medium text-yellow-700 bg-yellow-50 hover:bg-yellow-100"
              >
                🔗 Test API
              </button>
              <button 
                onClick={reindexAll} 
                disabled={reindexing || confluenceLinks.length === 0}
                className="flex items-center px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <RefreshCw className={`h-4 w-4 mr-2 ${reindexing ? 'animate-spin' : ''}`} />
                Reindex All
              </button>
              <button 
                onClick={saveConfiguration} 
                disabled={saving}
                className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-md text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Save className="h-4 w-4 mr-2" />
                {saving ? 'Saving...' : 'Save Configuration'}
              </button>
            </div>
          </div>
        </div>

        {/* Message */}
        {message && (
          <div className={`p-4 rounded-md ${message.includes('Failed') || message.includes('Please log') 
            ? 'bg-red-50 text-red-800 border border-red-200' 
            : 'bg-green-50 text-green-800 border border-green-200'
          }`}>
            {message}
          </div>
        )}

        {/* Configuration Form */}
        <div className="bg-white rounded-lg shadow-sm border">
          <div className="p-6 border-b">
            <h2 className="text-xl font-semibold text-gray-900">Confluence Links</h2>
            <p className="text-gray-600 mt-1">
              Add and configure Confluence pages or spaces to include in the RAG knowledge base
            </p>
          </div>
          
          <div className="p-6 space-y-6">
            {confluenceLinks.map((link, index) => (
              <div key={link.id || `new-${index}`} className="border border-gray-200 rounded-lg p-6 relative">
                <button
                  onClick={() => removeLink(index)}
                  className="absolute top-4 right-4 p-2 text-red-600 hover:text-red-800 hover:bg-red-50 rounded-md"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Title *
                    </label>
                    <input
                      type="text"
                      value={link.title}
                      onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateLink(index, 'title', e.target.value)}
                      placeholder="e.g., Configuration Validator"
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white placeholder-gray-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Confluence URL *
                    </label>
                    <div className="flex gap-2">
                      <input
                        type="url"
                        value={link.url}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateLink(index, 'url', e.target.value)}
                        placeholder="https://confluence.example.com/..."
                        className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white placeholder-gray-500"
                      />
                      {link.url && (
                        <button
                          onClick={() => window.open(link.url, '_blank')}
                          className="p-2 border border-gray-300 rounded-md hover:bg-gray-50"
                        >
                          <ExternalLink className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Space Key
                    </label>
                    <input
                      type="text"
                      value={link.space_key || ''}
                      onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateLink(index, 'space_key', e.target.value)}
                      placeholder="e.g., HCWF"
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white placeholder-gray-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Username
                    </label>
                    <input
                      type="text"
                      value={link.username || ''}
                      onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateLink(index, 'username', e.target.value)}
                      placeholder="Confluence username"
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white placeholder-gray-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Password/API Token
                    </label>
                    <input
                      type="password"
                      value={link.password || ''}
                      onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateLink(index, 'password', e.target.value)}
                      placeholder="Password or API token"
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white placeholder-gray-500"
                    />
                  </div>
                  
                  <div className="flex items-center space-x-4">
                    <label className="flex items-center">
                      <input
                        type="checkbox"
                        checked={link.is_active}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => updateLink(index, 'is_active', e.target.checked)}
                        className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                      />
                      <span className="ml-2 text-sm font-medium text-gray-700">Active</span>
                    </label>
                    {link.last_indexed && (
                      <span className="text-sm text-gray-500">
                        Last indexed: {new Date(link.last_indexed).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                </div>
                
                <div className="mt-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Description
                  </label>
                  <textarea
                    value={link.description || ''}
                    onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => updateLink(index, 'description', e.target.value)}
                    placeholder="Optional description of this link"
                    rows={2}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white placeholder-gray-500"
                  />
                </div>
              </div>
            ))}
            
            <button 
              onClick={addNewLink} 
              className="w-full flex items-center justify-center px-4 py-3 border-2 border-dashed border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:border-gray-400 hover:text-gray-700"
            >
              <Plus className="h-4 w-4 mr-2" />
              Add Confluence Link
            </button>
            
            {confluenceLinks.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                <p>No Confluence links configured yet.</p>
                <p>Click "Add Confluence Link" to get started.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}