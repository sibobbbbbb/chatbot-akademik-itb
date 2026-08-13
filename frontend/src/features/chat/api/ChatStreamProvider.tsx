import { useCallback, useMemo, useRef, useState, type ReactNode } from "react";
import { flushSync } from "react-dom";
import { useQueryClient } from "@tanstack/react-query";
import { ChatStreamContext } from "./chat-stream-context";
import type { ChatMessage, Source } from "../types";

type MessagesBySession = Record<string, ChatMessage[]>;

/**
 * Owns streaming state for every conversation, mounted above the router outlet
 * so a stream survives navigating to another chat — or away to an admin page.
 *
 * State is keyed by session id. It used to be one flat array and one boolean
 * shared by all conversations, so switching away mid-stream replaced the array
 * and the reader's `prev.map(m => m.id === botId)` silently stopped matching,
 * discarding the rest of the answer.
 */
export const ChatStreamProvider = ({
  children,
  currentSessionId,
}: {
  children: ReactNode;
  /** Used to decide whether a finishing answer needs flagging in the sidebar. */
  currentSessionId?: string;
}) => {
  const queryClient = useQueryClient();
  const [messagesBySession, setMessagesBySession] = useState<MessagesBySession>({});
  const [streamingSessions, setStreamingSessions] = useState<string[]>([]);
  const [finishedElsewhere, setFinishedElsewhere] = useState<string[]>([]);

  // One controller per session so aborting one stream can't cancel another.
  const abortControllersRef = useRef<Map<string, AbortController>>(new Map());
  // Read inside the stream's `finally`, which closes over a stale prop otherwise.
  const currentSessionRef = useRef(currentSessionId);
  currentSessionRef.current = currentSessionId;

  const setSessionMessages = useCallback(
    (
      sessionId: string,
      updater: ChatMessage[] | ((prev: ChatMessage[]) => ChatMessage[]),
    ) => {
      setMessagesBySession((prev) => {
        const current = prev[sessionId] ?? [];
        const next = typeof updater === "function" ? updater(current) : updater;
        return { ...prev, [sessionId]: next };
      });
    },
    [],
  );

  const isStreaming = useCallback(
    (sessionId?: string) => !!sessionId && streamingSessions.includes(sessionId),
    [streamingSessions],
  );

  const acknowledgeFinished = useCallback((sessionId: string) => {
    setFinishedElsewhere((prev) => prev.filter((id) => id !== sessionId));
  }, []);

  const sendMessage = useCallback(
    async (content: string, sessionId: string) => {
      if (!content.trim()) return;

      const userMessage: ChatMessage = {
        id: crypto.randomUUID(),
        sender: "user",
        content: content.trim(),
        created_at: new Date().toISOString(),
      };

      const botId = crypto.randomUUID();
      const botPlaceholder: ChatMessage = {
        id: botId,
        sender: "bot",
        content: "",
        created_at: new Date().toISOString(),
      };

      setSessionMessages(sessionId, (prev) => [...prev, userMessage, botPlaceholder]);
      setStreamingSessions((prev) =>
        prev.includes(sessionId) ? prev : [...prev, sessionId],
      );
      setFinishedElsewhere((prev) => prev.filter((id) => id !== sessionId));

      const controller = new AbortController();
      abortControllersRef.current.set(sessionId, controller);

      try {
        const response = await fetch(`${import.meta.env.VITE_API_URL}/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ message: content, session_id: sessionId }),
          signal: controller.signal,
        });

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
        // Buffer for an incomplete line split across read() calls
        let lineBuffer = "";
        // The current SSE event type, which persists across lines in a chunk
        let currentEvent = "";

        while (!done) {
          const { value, done: readerDone } = await reader.read();
          done = readerDone;
          if (!value) continue;

          const text = lineBuffer + decoder.decode(value, { stream: true });
          const lines = text.split("\n");
          lineBuffer = lines.pop() ?? "";

          for (const line of lines) {
            if (line.startsWith("event: ")) {
              currentEvent = line.slice(7).trim();
              continue;
            }

            if (line.startsWith("data: ")) {
              const data = line.slice(6);

              if (data.trim() === "[DONE]" || currentEvent === "done") {
                done = true;
                break;
              }

              if (currentEvent === "sources") {
                try {
                  const sources: Source[] = JSON.parse(data);
                  setSessionMessages(sessionId, (prev) =>
                    prev.map((m) => (m.id === botId ? { ...m, sources } : m)),
                  );
                } catch (e) {
                  console.error("[SSE] Failed to parse sources:", e);
                }
                continue;
              }

              try {
                const token = JSON.parse(data);
                flushSync(() => {
                  setSessionMessages(sessionId, (prev) =>
                    prev.map((m) =>
                      m.id === botId ? { ...m, content: m.content + token } : m,
                    ),
                  );
                });
              } catch (e) {
                console.error("[SSE] Failed to parse token:", e);
              }
              continue;
            }

            if (line === "") currentEvent = "";
          }
        }
      } catch (error: unknown) {
        if (error instanceof Error && error.name !== "AbortError") {
          console.error("Streaming error:", error);
          setSessionMessages(sessionId, (prev) =>
            prev.map((m) =>
              m.id === botId
                ? {
                    ...m,
                    content:
                      m.content + "\n\n*(Error: Failed to load server response)*",
                  }
                : m,
            ),
          );
        }
      } finally {
        setStreamingSessions((prev) => prev.filter((id) => id !== sessionId));
        abortControllersRef.current.delete(sessionId);

        // Only flag it if the reader is somewhere else — otherwise they just
        // watched the answer arrive and a badge would be noise.
        if (currentSessionRef.current !== sessionId) {
          setFinishedElsewhere((prev) =>
            prev.includes(sessionId) ? prev : [...prev, sessionId],
          );
        }

        queryClient.invalidateQueries({ queryKey: ["chat", "messages", sessionId] });
        queryClient.invalidateQueries({ queryKey: ["chat", "sessions"] });
      }
    },
    [queryClient, setSessionMessages],
  );

  const stopStreaming = useCallback((sessionId: string) => {
    abortControllersRef.current.get(sessionId)?.abort();
  }, []);

  const value = useMemo(
    () => ({
      messagesBySession,
      setSessionMessages,
      isStreaming,
      finishedElsewhere,
      acknowledgeFinished,
      sendMessage,
      stopStreaming,
    }),
    [
      messagesBySession,
      setSessionMessages,
      isStreaming,
      finishedElsewhere,
      acknowledgeFinished,
      sendMessage,
      stopStreaming,
    ],
  );

  return (
    <ChatStreamContext.Provider value={value}>{children}</ChatStreamContext.Provider>
  );
};
