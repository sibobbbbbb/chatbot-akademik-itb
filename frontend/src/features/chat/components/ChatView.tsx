import { useRef, useEffect, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { MessageSquare, Sparkles, Loader2 } from "lucide-react";
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { useChatStream } from "../api/useChatStream";
import { useChatMessages } from "../api/messages";
import { useChatSessions, useCreateSession } from "../api/sessions";
import { APP_COLORS } from "@/utils/constants";

/**
 * Chat View component
 */
export const ChatView = () => {
  const navigate = useNavigate();
  const { sessionId } = useParams();
  const { messages, setMessages, isTyping, sendMessage } = useChatStream();
  const { mutateAsync: createSession } = useCreateSession();

  // Load Messages
  const { data: historyData, isLoading: isHistoryLoading } =
    useChatMessages(sessionId);

  // Load Sessions
  const { data: sessionData } = useChatSessions();

  // Ref for auto-scrolling
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Get current session title for header
  const currentSession = sessionData?.sessions.find((s) => s.id === sessionId);
  const currentSessionTitle = sessionId
    ? currentSession?.title || "Loading..."
    : messages.length > 0
      ? messages[0].content.substring(0, 50) +
        (messages[0].content.length > 50 ? "..." : "")
      : "New Chat";

  const previousSessionIdRef = useRef<string | undefined>(undefined);

  // Sync chat history when sessionId changes
  useEffect(() => {
    // New Chat Session
    if (!sessionId) {
      setMessages([]);
      previousSessionIdRef.current = undefined;
      return;
    }

    // Existing Session
    if (historyData) {
      const isJustCreatedFromNewChat =
        previousSessionIdRef.current === undefined;

      // if from new chat
      if (isJustCreatedFromNewChat && isTyping) {
        previousSessionIdRef.current = sessionId;
        return;
      }

      // if from another session, load history
      setMessages(historyData.messages);
      previousSessionIdRef.current = sessionId;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, historyData, setMessages]);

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
      let activeSessionId = sessionId;

      if (!activeSessionId) {
        const newTitle =
          content.slice(0, 50) + (content.length > 50 ? "..." : "");
        const newSession = await createSession(newTitle);
        activeSessionId = newSession.id;
        navigate(`/chat/${activeSessionId}`, { replace: true });
      }
      await sendMessage(content, activeSessionId);
    },
    [sessionId, createSession, navigate, sendMessage],
  );

  return (
    <div className="flex-1 flex flex-col h-full bg-gray-50">
      {/* Chat Header */}
      <header className="px-6 py-4 border-b border-gray-200 bg-white shrink-0">
        <div className="flex items-center gap-3">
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
        {isHistoryLoading ? (
          /* Loading State */
          <div className="flex-1 flex items-center justify-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
          </div>
        ) : messages.length === 0 ? (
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
                isTyping && message.sender === "bot" && message.content === "";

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

      {/* Input Area */}
      <div className="p-4 bg-white border-t border-gray-200 shrink-0">
        <div className="max-w-3xl mx-auto">
          <ChatInput
            key={sessionId ?? "new"}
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
