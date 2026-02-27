import { useState, useRef, useEffect, useCallback } from "react";
import { MessageSquare, Sparkles } from "lucide-react";
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { APP_COLORS } from "@/utils/constants";
import { useChatStream } from "../api/useChatStream";

/**
 * Chat View component
 */
export const ChatView = () => {
  const { messages, isTyping, sendMessage } = useChatStream();
  const [currentSessionTitle, setCurrentSessionTitle] = useState("New Chat");

  // Ref for auto-scrolling
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping, scrollToBottom]);

  // Handle sending a message
  const handleSendMessage = useCallback(
    async (content: string) => {
      if (messages.length === 0) {
        setCurrentSessionTitle(
          content.slice(0, 50) + (content.length > 50 ? "..." : ""),
        );
      }
      await sendMessage(content);
    },
    [messages.length, sendMessage],
  );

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
            <p className="text-xs text-gray-400">{messages.length} messages</p>
          </div>
        </div>
      </header>

      {/* Messages Area */}
      <div ref={scrollContainerRef} className="flex-1 overflow-y-auto">
        {/* Empty State */}
        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center py-16 px-4 h-full">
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
              Ask me anything about ITB academic information, courses,
              schedules, or campus services.
            </p>
          </div>
        ) : (
          /* Messages List */
          <div className="py-6 px-4 space-y-6">
            {messages.map((message) => {
              const isWaitingForStream =
                isTyping && message.role === "bot" && message.content === "";

              return (
                <MessageBubble
                  key={message.id}
                  message={message}
                  isStreaming={isWaitingForStream}
                />
              );
            })}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input Area - Fixed at bottom */}
      <div className="p-4 bg-white border-t border-gray-200 shrink-0">
        <div className="max-w-3xl mx-auto">
          <ChatInput
            onSend={handleSendMessage}
            isLoading={isTyping}
            placeholder="Ask me about ITB academic information..."
          />
          <p className="text-xs text-gray-400 text-center mt-3">
            ITB Academic Chatbot may produce inaccurate information. Verify
            important details.
          </p>
        </div>
      </div>
    </div>
  );
};
