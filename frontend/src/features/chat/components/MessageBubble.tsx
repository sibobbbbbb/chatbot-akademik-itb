import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChevronDown, ChevronUp } from "lucide-react";
import { TypingIndicator } from "./TypingIndicator";
import type { MessageBubbleProps } from "../types";

export const MessageBubble = ({ message, isStreaming }: MessageBubbleProps) => {
  const isUser = message.sender === "user";
  const [sourcesExpanded, setSourcesExpanded] = useState(false);

  const hasSources =
    !isUser && !isStreaming && message.sources && message.sources.length > 0;

  return (
    <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] md:max-w-[75%] px-5 py-3 ${
          isUser
            ? "bg-[#083785] text-white rounded-2xl rounded-tr-sm"
            : "bg-white border border-gray-200 text-gray-800 rounded-2xl rounded-tl-sm shadow-sm"
        }`}
      >
        {/* ── Message content ── */}
        {isStreaming ? (
          <TypingIndicator className="py-1" />
        ) : isUser ? (
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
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

        {/* ── Timestamp ── */}
        {!isStreaming && (
          <div
            className={`text-[10px] mt-2 text-right ${
              isUser ? "text-blue-200" : "text-gray-400"
            }`}
          >
            {new Date(message.created_at).toLocaleTimeString("id-ID", {
              hour: "2-digit",
              minute: "2-digit",
            })}
          </div>
        )}

        {/* ── Sources panel (bot messages only) ── */}
        {hasSources && (
          <div className="mt-3 pt-3 border-t border-gray-100">
            <button
              onClick={() => setSourcesExpanded((prev) => !prev)}
              className="flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800 transition-colors"
            >
              {sourcesExpanded ? (
                <>
                  <ChevronUp size={13} />
                  Sembunyikan Sumber
                </>
              ) : (
                <>
                  <ChevronDown size={13} />
                  Lihat Sumber ({message.sources!.length})
                </>
              )}
            </button>

            {sourcesExpanded && (
              <div className="mt-2 space-y-2">
                {message.sources!.map((source, idx) => (
                  <div
                    key={idx}
                    className="bg-gray-50 border border-gray-100 rounded-lg p-3"
                  >
                    <p className="text-xs font-semibold text-gray-800 leading-snug">
                      {source.document_name}
                    </p>
                    {source.document_version && (
                      <p className="text-[10px] text-gray-400 mt-0.5">
                        {source.document_version}
                      </p>
                    )}
                    <p className="mt-1.5 text-[11px] font-mono text-gray-600 leading-relaxed line-clamp-3">
                      {source.snippet}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
