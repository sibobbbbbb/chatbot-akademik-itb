import { useRef, useEffect, useCallback } from "react";
import { useParams, useNavigate, useOutletContext } from "react-router-dom";
import { Sparkles, Loader2, ArrowRight, Menu } from "lucide-react";

const PROMPT_SUGGESTIONS = [
  "Tanya tentang peraturan akademik ITB",
  "Berapa SKS maksimal yang bisa diambil per semester?",
  "Bagaimana prosedur pengajuan cuti akademik?",
  "Apa sanksi bagi mahasiswa yang terbukti melakukan kecurangan akademik?",
];
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { useChatStream } from "../api/useChatStream";
import { useChatMessages } from "../api/messages";
import { useChatSessions, useCreateSession } from "../api/sessions";


/**
 * Chat View component
 */
export const ChatView = () => {
  const navigate = useNavigate();
  const { sessionId } = useParams();
  const { openSidebar } = useOutletContext<{ openSidebar: () => void }>();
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

    // Already synced this session locally — a background refetch (e.g. the
    // invalidateQueries call that fires right after a stream finishes) must
    // never clobber messages we already streamed/loaded for it.
    if (previousSessionIdRef.current === sessionId) {
      return;
    }

    // Existing Session
    if (historyData) {
      const isJustCreatedFromNewChat =
        previousSessionIdRef.current === undefined;

      // if from new chat and still streaming, don't overwrite
      if (isJustCreatedFromNewChat && isTyping) {
        previousSessionIdRef.current = sessionId;
        return;
      }

      // only replace messages when history has content (DB save may not be done yet)
      if (historyData.messages.length > 0) {
        setMessages(historyData.messages);
      }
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
    <div className="flex-1 flex flex-col h-full bg-[#0f1419]">
      {/* Chat Header */}
      <header className="px-4 py-3 border-b border-[#192435] bg-[#111822] shrink-0">
        <div className="flex items-center gap-3">
          {/* Hamburger — mobile/tablet only */}
          <button
            onClick={openSidebar}
            className="lg:hidden p-2 rounded-lg hover:bg-[#162030] transition-colors shrink-0"
            aria-label="Open menu"
          >
            <Menu size={20} className="text-[#8a9bb0]" />
          </button>
          <div className="min-w-0">
            <h2 className="text-base font-semibold text-white truncate">
              {currentSessionTitle}
            </h2>
            <p className="text-xs text-[#5a7080]">{messages.length} pesan</p>
          </div>
        </div>
      </header>

      {/* Messages Area */}
      <div ref={scrollContainerRef} className="flex-1 overflow-y-auto">
        {/* Empty State */}
        {isHistoryLoading ? (
          /* Loading State */
          <div className="flex-1 flex items-center justify-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-[#5a7080]" />
          </div>
        ) : messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center py-16 px-4 h-full">
            <div className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4 bg-[#1e3a5f]/20">
              <Sparkles size={28} className="text-[#2d9596]" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">
              Chatbot Akademik ITB
            </h3>
            <p className="text-sm text-[#5a7080] text-center max-w-sm mb-6">
              Asisten akademik berbasis AI. Tanya apa saja seputar informasi akademik ITB.
            </p>
            <div className="flex flex-wrap gap-2 justify-center max-w-md">
              {PROMPT_SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => handleSendMessage(suggestion)}
                  className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#162030] border border-[#1e2d3d] text-sm text-[#8a9bb0] hover:border-[#2d9596]/40 hover:text-[#2d9596] hover:bg-[#1e3a5f]/10 transition-all duration-200 text-left"
                >
                  <ArrowRight size={13} className="shrink-0 opacity-60" />
                  {suggestion}
                </button>
              ))}
            </div>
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
      <div className="p-4 bg-[#111822] border-t border-[#192435] shrink-0">
        <div className="max-w-3xl mx-auto">
          <ChatInput
            key={sessionId ?? "new"}
            onSend={handleSendMessage}
            isLoading={isTyping}
            placeholder="Tanyakan seputar informasi akademik ITB..."
          />
          <p className="text-xs text-[#5a7080] text-center mt-3">
            Chatbot Akademik ITB mungkin menghasilkan informasi yang tidak akurat. Verifikasi hal penting sebelum mengambil keputusan.
          </p>
        </div>
      </div>
    </div>
  );
};
