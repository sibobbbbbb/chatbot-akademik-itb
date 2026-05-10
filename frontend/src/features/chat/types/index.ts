// Chat Message Types
export type MessageSender = 'user' | 'bot';

export interface Source {
  document_id: string | null;
  document_name: string;
  document_version: string | null;
  chunk_index: number | null;
  snippet: string;
  previous_snippet?: string | null;
  next_snippet?: string | null;
  page_number?: number | null;
  similarity_score: number;
}

export interface ChatMessage {
  id: string;
  sender: MessageSender;
  content: string;
  created_at: string;
  sources?: Source[];
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

// API Response Types
export interface ChatSessionListResponse {
  sessions: ChatSession[];
  total: number;
}

export interface ChatMessagesResponse {
  messages: ChatMessage[];
  session_id: string;
}

// Props Types for Components
export interface MessageBubbleProps {
  message: ChatMessage;
  isStreaming?: boolean;
}

export interface ChatInputProps {
  onSend: (message: string) => void;
  isLoading?: boolean;
  disabled?: boolean;
  placeholder?: string;
}

export interface TypingIndicatorProps {
  className?: string;
}

export interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
  sessions: ChatSession[];
  currentSessionId?: string;
  onNewChat: () => void;
  onSelectSession: (sessionId: string) => void;
  isCollapsed?: boolean;
  onToggleCollapse?: () => void;
}