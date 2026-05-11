import { useState, useRef, useCallback } from "react";
import { flushSync } from "react-dom";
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

      console.log("[SSE] Opening fetch stream to /chat/stream");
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

      console.log("[SSE] Response status:", response.status, "ok:", response.ok);

      if (!response.ok) {
        if (response.status === 401) {
          window.dispatchEvent(new CustomEvent("auth:unauthorized"));
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder("utf-8");

      if (!reader) throw new Error("Browser does not support streaming API");

      let done = false;
      // Buffer for incomplete lines split across read() calls
      let lineBuffer = "";
      // Track the current SSE event type across lines within a chunk
      let currentEvent = "";
      let tokenCount = 0;

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;

        if (value) {
          const chunk = decoder.decode(value, { stream: true });
          // Prepend leftover partial line from the previous read
          const text = lineBuffer + chunk;
          const lines = text.split("\n");
          // Last element may be an incomplete line — hold it for the next read
          lineBuffer = lines.pop() ?? "";

          for (const line of lines) {
            // ── Event type line
            if (line.startsWith("event: ")) {
              currentEvent = line.slice(7).trim();
              console.log("[SSE] event:", currentEvent);
              continue;
            }

            // ── Data line
            if (line.startsWith("data: ")) {
              const data = line.slice(6);

              // Legacy sentinel
              if (data.trim() === "[DONE]") {
                console.log("[SSE] received [DONE] sentinel");
                done = true;
                break;
              }

              if (currentEvent === "done") {
                console.log("[SSE] stream done, total tokens:", tokenCount);
                done = true;
                break;
              }

              if (currentEvent === "sources") {
                try {
                  const sources: Source[] = JSON.parse(data);
                  console.log("[SSE] sources received, count:", sources.length);
                  setMessages((prev) =>
                    prev.map((msg) =>
                      msg.id === botId ? { ...msg, sources } : msg,
                    ),
                  );
                  onSources?.(sources);
                } catch (e) {
                  console.error("[SSE] Failed to parse sources:", e, "raw:", data.slice(0, 100));
                }
                continue;
              }

              // "token" event OR no event type (legacy plain data: format)
              try {
                const parsedToken = JSON.parse(data);
                tokenCount++;
                if (tokenCount <= 5 || tokenCount % 20 === 0) {
                  console.log(`[SSE] token #${tokenCount}:`, String(parsedToken).slice(0, 50));
                }
                flushSync(() => {
                  setMessages((prev) =>
                    prev.map((msg) =>
                      msg.id === botId
                        ? { ...msg, content: msg.content + parsedToken }
                        : msg,
                    ),
                  );
                });
                if (tokenCount <= 5) {
                  console.log(`[SSE] state updated after token #${tokenCount}`);
                }
              } catch (e) {
                console.error("[SSE] Failed to parse token:", e, "raw:", data.slice(0, 100));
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
      console.log("[SSE] Reader loop exited, total tokens:", tokenCount);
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
