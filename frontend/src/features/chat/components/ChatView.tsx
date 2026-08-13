import { useRef, useEffect, useCallback } from "react";
import { useParams, useNavigate, useOutletContext } from "react-router-dom";
import { Loader2, Menu } from "lucide-react";
import { useAuthUser } from "@/features/auth/api/auth";
import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";

const PROMPT_SUGGESTION_KEYS: TranslationKey[] = [
  "chat.suggestion.1",
  "chat.suggestion.2",
  "chat.suggestion.3",
  "chat.suggestion.4",
];

const getGreetingKey = (): TranslationKey => {
  const hour = new Date().getHours();
  if (hour < 10) return "chat.greeting.morning";
  if (hour < 15) return "chat.greeting.afternoon";
  if (hour < 18) return "chat.greeting.evening";
  return "chat.greeting.night";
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
  const { t } = useI18n();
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
            aria-label={t("nav.openMenu")}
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
              <h1 className="font-serif text-3xl sm:text-[2.25rem] leading-tight tracking-[-0.01em] text-foreground mb-8">
                {t(getGreetingKey())}
                {firstName ? `, ${firstName}` : ""}
              </h1>

              <ChatInput
                key={sessionId ?? "new"}
                onSend={handleSendMessage}
                isLoading={isTyping}
                placeholder={t("chat.placeholder")}
              />

              <div className="mt-10">
                <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-faint-foreground">
                  {t("chat.commonQuestions")}
                </p>
                <div className="mt-2">
                  {PROMPT_SUGGESTION_KEYS.map((key) => (
                    <button
                      key={key}
                      onClick={() => handleSendMessage(t(key))}
                      className="w-full text-left border-t border-border py-3 text-[15px]
                                 text-foreground-secondary hover:text-foreground transition-colors"
                    >
                      {t(key)}
                    </button>
                  ))}
                </div>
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
              placeholder={t("chat.placeholder")}
            />
            <p className="text-xs text-faint-foreground text-center mt-2.5">
              {t("chat.disclaimer")}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
