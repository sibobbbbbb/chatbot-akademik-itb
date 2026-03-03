import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { TypingIndicator } from "./TypingIndicator";
import type { ChatMessage } from "../types";

export interface MessageBubbleProps {
  message: ChatMessage;
  isStreaming?: boolean;
}

export const MessageBubble = ({ message, isStreaming }: MessageBubbleProps) => {
  const isUser = message.sender === "user";

  return (
    <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] md:max-w-[75%] px-5 py-3 ${
          isUser
            ? "bg-[#083785] text-white rounded-2xl rounded-tr-sm"
            : "bg-white border border-gray-200 text-gray-800 rounded-2xl rounded-tl-sm shadow-sm"
        }`}
      >
        {isStreaming ? (
          <TypingIndicator className="py-1" />
        ) : isUser ? (
          <p className="whitespace-pre-wrap leading-relaxed">
            {message.content}
          </p>
        ) : (
          <div
            className="prose prose-sm md:prose-base prose-slate max-w-none 
                          prose-p:leading-relaxed prose-pre:bg-gray-800 prose-pre:text-gray-100"
          >
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}

        {!isStreaming && (
          <div
            className={`text-[10px] mt-2 text-right ${isUser ? "text-blue-200" : "text-gray-400"}`}
          >
            {new Date(message.created_at).toLocaleTimeString("id-ID", {
              hour: "2-digit",
              minute: "2-digit",
            })}
          </div>
        )}
      </div>
    </div>
  );
};
