export interface User {
  username: string;
  id?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  password: string;
  confirm_password: string;
}

export interface ChatMessage {
  id: string;
  user_message: string;
  bot_response: string;
  timestamp: string;
  sources?: DocumentSource[];
}

export interface DocumentSource {
  title: string;
  content: string;
  url?: string;
  similarity_score?: number;
}

export interface ChatRequest {
  message: string;
}

export interface ChatResponse {
  response: string;
  timestamp: string;
  sources: DocumentSource[];
}

export interface RagStatus {
  available: boolean;
  status: string;
  documents_count?: number;
}

export interface ApiError {
  detail: string;
  status_code?: number;
}

export interface LoadingState {
  isLoading: boolean;
  message?: string;
}