import { useState, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { ChatMessage } from "../types";

export function useChatStream() {
  const queryClient = useQueryClient();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isTyping, setIsTyping] = useState(false);

  // AbortController to cancel stream if the user navigates away
  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(async (content: string,sessionId?: string) => {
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
          headers: {
            "Content-Type": "application/json",
          },
          credentials: "include",
          body: JSON.stringify({ message: content, session_id: sessionId }),
          signal: abortControllerRef.current.signal,
        },
      );

      if (!response.ok) {
        if (response.status === 401) {
          window.location.href = "/login";
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      // Start processing byte stream
      const reader = response.body?.getReader();
      const decoder = new TextDecoder("utf-8");

      if (!reader) throw new Error("Browser does not support streaming API");

      let done = false;

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;

        if (value) {
          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split("\n");

          for (const line of lines) {
            if (line.startsWith("data: ")) {
              const data = line.replace("data: ", "");

              if (data.trim() === "[DONE]") {
                done = true;
                break;
              }

              // Update the empty bot message
              try {
                const parsedToken = JSON.parse(data);

                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === botId
                      ? { ...msg, content: msg.content + parsedToken }
                      : msg
                  )
                );
              } catch (e: unknown) {
                console.error("Failed to parse token:", e);
                console.error("Gagal parse:", data);
              }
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
  }, [queryClient]);

  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
  }, []);

  return {
    messages,
    setMessages,
    isTyping,
    sendMessage,
    stopStreaming,
  };
}
