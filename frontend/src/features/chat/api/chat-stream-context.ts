import { createContext, useContext } from "react";
import type { ChatMessage, Source } from "../types";

export interface ChatStreamContextValue {
  messagesBySession: Record<string, ChatMessage[]>;
  setSessionMessages: (
    sessionId: string,
    updater: ChatMessage[] | ((prev: ChatMessage[]) => ChatMessage[]),
  ) => void;
  isStreaming: (sessionId?: string) => boolean;
  /** Sessions whose answer finished while the user was looking elsewhere. */
  finishedElsewhere: string[];
  acknowledgeFinished: (sessionId: string) => void;
  sendMessage: (content: string, sessionId: string) => Promise<void>;
  stopStreaming: (sessionId: string) => void;
  onSources?: (sources: Source[]) => void;
}

export const ChatStreamContext = createContext<ChatStreamContextValue | null>(null);

export const useChatStream = () => {
  const ctx = useContext(ChatStreamContext);
  if (!ctx) {
    throw new Error("useChatStream must be used within a ChatStreamProvider");
  }
  return ctx;
};
