import { useState, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { ChatMessage, Source } from "../types";

interface UseChatStreamOptions {
  onSources?: (sources: Source[]) => void;
}

export function useChatStream({ onSources }: UseChatStreamOptions = {}) {
  const queryClient = useQueryClient();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isTyping, setIsTyping] = useState(false);

  // AbortController to cancel stream if the user navigates away
  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(async (content: string, sessionId?: string) => {
    if (!content.trim()) return;

    // Create user message object
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      sender: "user",
      content: content.trim(),
      created_at: new Date().toISOString(),
    };

    // Create placeholder for bot message
    const botId = crypto.randomUUID();
    const botPlaceholder: ChatMessage = {
      id: botId,
      sender: "bot",
      content: "",
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage, botPlaceholder]);
    setIsTyping(true);

    try {
      abortControllerRef.current = new AbortController();

      const response = await fetch(
        `${import.meta.env.VITE_API_URL}/chat/stream`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ message: content, session_id: sessionId }),
          signal: abortControllerRef.current.signal,
        },
      );

      if (!response.ok) {
        if (response.status === 401) window.location.href = "/login";
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder("utf-8");

      if (!reader) throw new Error("Browser does not support streaming API");

      let done = false;
      // Track the current SSE event type across lines within a chunk
      let currentEvent = "";

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;

        if (value) {
          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split("\n");

          for (const line of lines) {
            // ── Event type line 
            if (line.startsWith("event: ")) {
              currentEvent = line.slice(7).trim();
              continue;
            }

            // ── Data line
            if (line.startsWith("data: ")) {
              const data = line.slice(6);

              // Legacy sentinel — kept for backwards compatibility
              if (data.trim() === "[DONE]") {
                done = true;
                break;
              }

              if (currentEvent === "done") {
                done = true;
                break;
              }

              if (currentEvent === "sources") {
                try {
                  const sources: Source[] = JSON.parse(data);
                  // Attach sources to the bot message before any tokens arrive
                  setMessages((prev) =>
                    prev.map((msg) =>
                      msg.id === botId ? { ...msg, sources } : msg,
                    ),
                  );
                  onSources?.(sources);
                } catch (e) {
                  console.error("Failed to parse sources event:", e);
                }
                continue;
              }

              // "token" event OR no event type (legacy plain data: format)
              try {
                const parsedToken = JSON.parse(data);
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === botId
                      ? { ...msg, content: msg.content + parsedToken }
                      : msg,
                  ),
                );
              } catch (e) {
                console.error("Failed to parse token:", e);
                console.error("Raw data:", data);
              }
              continue;
            }

            // ── Empty line = end of SSE event block
            if (line === "") {
              currentEvent = "";
            }
          }
        }
      }
    } catch (error: unknown) {
      if (error instanceof Error && error.name !== "AbortError") {
        console.error("Streaming error:", error);
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === botId
              ? {
                  ...msg,
                  content:
                    msg.content +
                    "\n\n*(Error: Failed to load server response)*",
                }
              : msg,
          ),
        );
      }
    } finally {
      setIsTyping(false);
      abortControllerRef.current = null;
      if (sessionId) {
        queryClient.invalidateQueries({ queryKey: ["chat", "messages", sessionId] });
        queryClient.invalidateQueries({ queryKey: ["chat", "sessions"] });
      }
    }
  }, [queryClient, onSources]);

  const stopStreaming = useCallback(() => {
    abortControllerRef.current?.abort();
  }, []);

  return {
    messages,
    setMessages,
    isTyping,
    sendMessage,
    stopStreaming,
  };
}
