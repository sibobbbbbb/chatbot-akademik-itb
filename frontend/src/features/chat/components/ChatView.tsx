import { useRef, useEffect, useCallback } from "react";
import { useParams, useNavigate, useOutletContext } from "react-router-dom";
import { Sparkles, Loader2, Menu } from "lucide-react";
import { useAuthUser } from "@/features/auth/api/auth";

const PROMPT_SUGGESTIONS = [
  "Tanya tentang peraturan akademik ITB",
  "Berapa SKS maksimal yang bisa diambil per semester?",
  "Bagaimana prosedur pengajuan cuti akademik?",
  "Apa sanksi bagi mahasiswa yang terbukti melakukan kecurangan akademik?",
];

const getTimeGreeting = () => {
  const hour = new Date().getHours();
  if (hour < 10) return "Selamat pagi";
  if (hour < 15) return "Selamat siang";
  if (hour < 18) return "Selamat sore";
  return "Selamat malam";
};

import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { useChatStream } from "../api/useChatStream";
import { useChatMessages } from "../api/messages";
import { useCreateSession } from "../api/sessions";


/**
 * Chat View component
 */
export const ChatView = () => {
  const navigate = useNavigate();
  const { sessionId } = useParams();
  const { openSidebar } = useOutletContext<{ openSidebar: () => void }>();
  const { messages, setMessages, isTyping, sendMessage } = useChatStream();
  const { mutateAsync: createSession } = useCreateSession();
  const { data: user } = useAuthUser();
  const firstName = user?.full_name?.split(" ")[0];

  // Load Messages
  const { data: historyData, isLoading: isHistoryLoading } =
    useChatMessages(sessionId);

  // Ref for auto-scrolling
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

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

  const isEmpty = !isHistoryLoading && messages.length === 0;

  return (
    <div className="flex-1 flex flex-col h-full bg-background">
      {/* Chat Header — minimal, blends with canvas */}
      <header className="px-4 py-3 shrink-0">
        <div className="flex items-center gap-3">
          {/* Hamburger — mobile/tablet only */}
          <button
            onClick={openSidebar}
            className="lg:hidden p-2 -ml-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors shrink-0"
            aria-label="Open menu"
          >
            <Menu size={20} className="text-muted-foreground" />
          </button>
        </div>
      </header>

      {/* Messages Area */}
      <div ref={scrollContainerRef} className="flex-1 overflow-y-auto">
        {isHistoryLoading ? (
          /* Loading State */
          <div className="flex-1 flex items-center justify-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-faint-foreground" />
          </div>
        ) : isEmpty ? (
          /* Empty State — centered greeting + hero composer */
          <div className="flex-1 flex flex-col items-center justify-center h-full px-4">
            <div className="w-full max-w-2xl">
              <div className="flex items-center gap-3 mb-8 justify-center">
                <Sparkles size={26} style={{ color: "var(--color-accent)" }} strokeWidth={1.75} />
                <h1 className="text-3xl sm:text-[2.25rem] font-medium text-foreground tracking-tight">
                  {getTimeGreeting()}
                  {firstName ? `, ${firstName}` : ""}
                </h1>
              </div>

              <div className="mb-5">
                <ChatInput
                  key={sessionId ?? "new"}
                  onSend={handleSendMessage}
                  isLoading={isTyping}
                  placeholder="Tanyakan seputar informasi akademik ITB..."
                />
              </div>

              <div className="flex flex-wrap gap-2 justify-center">
                {PROMPT_SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => handleSendMessage(suggestion)}
                    className="flex items-center gap-1.5 px-3.5 py-2 rounded-full border border-border text-sm text-foreground-secondary hover:bg-black/5 dark:hover:bg-white/5 hover:border-border-strong transition-colors text-left"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          /* Messages List */
          <div className="max-w-3xl mx-auto py-8 px-4 space-y-8">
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

      {/* Input Area — hidden on empty state, composer already shown as hero above */}
      {!isEmpty && (
        <div className="px-4 pb-4 pt-2 shrink-0">
          <div className="max-w-3xl mx-auto">
            <ChatInput
              key={sessionId ?? "new"}
              onSend={handleSendMessage}
              isLoading={isTyping}
              placeholder="Tanyakan seputar informasi akademik ITB..."
            />
            <p className="text-xs text-faint-foreground text-center mt-2.5">
              Chatbot Akademik ITB mungkin menghasilkan informasi yang tidak akurat. Verifikasi hal penting sebelum mengambil keputusan.
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
