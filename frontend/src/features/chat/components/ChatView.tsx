import { useState, useRef, useEffect, useCallback } from 'react';
import { MessageSquare, Sparkles } from 'lucide-react';
import { MessageBubble } from './MessageBubble';
import { ChatInput } from './ChatInput';
import type { ChatMessage } from '@/features/chat/types';
import { APP_COLORS } from '@/utils/constants';

// Initial bot greeting message
const INITIAL_BOT_MESSAGE: ChatMessage = {
  id: 'initial',
  role: 'assistant',
  content: 'Hello! I am the ITB Academic Chatbot. I can help you with academic information, course details, campus services, and more. How can I assist you today?',
  created_at: new Date().toISOString(),
};

/**
 * Chat View component
 */
export const ChatView = () => {
  // State for messages (demo data - will be connected to API)
  const [messages, setMessages] = useState<ChatMessage[]>([INITIAL_BOT_MESSAGE]);
  const [isLoading, setIsLoading] = useState(false);
  const [currentSessionTitle, setCurrentSessionTitle] = useState('New Chat');

  // Ref for auto-scrolling
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // Handle sending a message
  const handleSendMessage = useCallback(async (content: string) => {
    // Add user message
    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);

    // Update session title from first user message
    if (messages.length === 1) {
      setCurrentSessionTitle(content.slice(0, 50) + (content.length > 50 ? '...' : ''));
    }

    // Simulate bot response (will be replaced with API call)
    setIsLoading(true);

    // Add typing indicator message
    const typingMessage: ChatMessage = {
      id: 'typing',
      role: 'assistant',
      content: '',
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, typingMessage]);

    // Simulate API delay
    await new Promise((resolve) => setTimeout(resolve, 1500));

    // Replace typing with actual response
    const botMessage: ChatMessage = {
      id: `bot-${Date.now()}`,
      role: 'assistant',
      content: `I received your question about "${content}". This is a demo response. The actual implementation will connect to the ITB Academic RAG system to provide accurate academic information.`,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => prev.filter((m) => m.id !== 'typing').concat(botMessage));
    setIsLoading(false);
  }, [messages.length]);

  return (
    <div className="flex-1 flex flex-col h-full bg-gray-50">
      {/* Chat Header */}
      <header className="px-6 py-4 border-b border-gray-200 bg-white shrink-0">
        <div className="max-w-3xl mx-auto flex items-center gap-3">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
            style={{ backgroundColor: `${APP_COLORS.ITB_NAVY}15` }}
          >
            <MessageSquare size={18} style={{ color: APP_COLORS.ITB_NAVY }} />
          </div>
          <div className="min-w-0">
            <h2 className="text-lg font-semibold text-gray-800 truncate">
              {currentSessionTitle}
            </h2>
            <p className="text-xs text-gray-400">
              {messages.length} messages
            </p>
          </div>
        </div>
      </header>

      {/* Messages Area */}
      <div
        ref={scrollContainerRef}
        className="flex-1 overflow-y-auto"
      >
        {/* Empty State */}
        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center py-16 px-4">
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4"
              style={{ backgroundColor: `${APP_COLORS.ITB_NAVY}15` }}
            >
              <Sparkles size={28} style={{ color: APP_COLORS.ITB_NAVY }} />
            </div>
            <h3 className="text-lg font-semibold text-gray-700 mb-2">
              Start a Conversation
            </h3>
            <p className="text-sm text-gray-500 text-center max-w-sm">
              Ask me anything about ITB academic information, courses, schedules, or campus services.
            </p>
          </div>
        ) : (
          /* Messages List */
          <div className="py-6 px-4 space-y-6">
            {messages.map((message) => (
              <MessageBubble
                key={message.id}
                message={message}
                isStreaming={message.id === 'typing'}
              />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input Area - Fixed at bottom */}
      <div className="p-4 bg-white border-t border-gray-200 shrink-0">
        <div className="max-w-3xl mx-auto">
          <ChatInput
            onSend={handleSendMessage}
            isLoading={isLoading}
            placeholder="Ask me about ITB academic information..."
          />
          <p className="text-xs text-gray-400 text-center mt-3">
            ITB Academic Chatbot may produce inaccurate information. Verify important details.
          </p>
        </div>
      </div>
    </div>
  );
};