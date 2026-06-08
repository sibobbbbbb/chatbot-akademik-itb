import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChevronDown, ChevronUp, Bot } from "lucide-react";
import { TypingIndicator } from "./TypingIndicator";
import type { MessageBubbleProps } from "../types";

export const MessageBubble = ({ message, isStreaming }: MessageBubbleProps) => {
  const isUser = message.sender === "user";
  const [sourcesExpanded, setSourcesExpanded] = useState(false);

  const hasSources =
    !isUser && !isStreaming && message.sources && message.sources.length > 0;

  return (
    <div className={`flex w-full items-start gap-2 ${isUser ? "justify-end" : "justify-start"} group`}>
      {/* Bot avatar */}
      {!isUser && (
        <div className="w-7 h-7 rounded-full bg-[#1e3a5f]/30 border border-[#1e3a5f]/50 flex items-center justify-center shrink-0 mt-0.5">
          <Bot size={13} className="text-[#2d9596]" />
        </div>
      )}
      <div
        className={`w-full sm:max-w-[85%] md:max-w-[75%] px-5 py-3 ${
          isUser
            ? "bg-[#1e3a5f] text-white rounded-2xl rounded-tr-sm"
            : "bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] rounded-2xl rounded-tl-sm"
        }`}
      >
        {/* ── Message content ── */}
        {isStreaming ? (
          <div className="flex items-center gap-2 py-1">
            <span className="text-xs text-[#5a7080]">Bot sedang memproses...</span>
            <TypingIndicator />
          </div>
        ) : isUser ? (
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        ) : (
          <div
            className="prose prose-sm md:prose-base prose-invert max-w-none
                        prose-p:leading-relaxed prose-pre:bg-[#111822] prose-pre:text-[#c8c0b4]
                        prose-headings:text-white prose-strong:text-white prose-code:text-[#2d9596]"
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
              isUser ? "text-[#93c5fd]/70" : "text-[#5a7080]"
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
          <div data-testid="source-document-panel" className="mt-3 pt-3 border-t border-[#1e2d3d]">
            <button
              onClick={() => setSourcesExpanded((prev) => !prev)}
              className="flex items-center gap-1 text-xs font-medium text-[#2d9596] hover:text-[#7ab8c8] transition-colors"
            >
              {sourcesExpanded ? (
                <>
                  <ChevronUp size={13} />
                  Sembunyikan Referensi
                </>
              ) : (
                <>
                  <ChevronDown size={13} />
                  Lihat Referensi Dokumen
                </>
              )}
            </button>

            {sourcesExpanded && (
              <div className="mt-2 space-y-2">
                {[...message.sources!]
                  .sort((a, b) => b.similarity_score - a.similarity_score)
                  .map((source, idx) => (
                    <SourceItem key={idx} source={source} />
                  ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

const SourceItem = ({ source }: { source: import("../types").Source }) => {
  const [showContext, setShowContext] = useState(false);
  const matchPercentage = Math.round(source.similarity_score * 100);
  
  const hasContext = !!(source.previous_snippet || source.next_snippet) && matchPercentage === 100;

  const cleanSnippet = (text: string) => {
    return text.replace(/\[Struktur Dokumen:.*?\]\s*/g, '').trim();
  };

  return (
    <div data-testid="source-document-item" className="bg-[#111822] border border-[#1e2d3d] rounded-lg p-3">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-xs font-semibold text-[#c8c0b4] leading-snug">
            {source.document_name.split(' (')[0]}
          </p>
        </div>
      </div>
      
      <div className="mt-2.5 text-[11px] font-sans leading-relaxed text-justify">
        {showContext && source.previous_snippet && (
          <p className="text-[#5a7080] mb-2 opacity-80 border-l-2 border-[#2a3d50] pl-2.5">{cleanSnippet(source.previous_snippet)}</p>
        )}

        <p className={`text-[#8a9bb0] ${showContext ? 'text-[#c8c0b4] bg-[#1e3a5f]/20 p-2.5 rounded border-l-2 border-[#06b6d4]' : 'line-clamp-3'}`}>
          {cleanSnippet(source.snippet)}
        </p>

        {showContext && source.next_snippet && (
          <p className="text-[#5a7080] mt-2 opacity-80 border-l-2 border-[#2a3d50] pl-2.5">{cleanSnippet(source.next_snippet)}</p>
        )}
      </div>

      {hasContext && (
        <button
          onClick={() => setShowContext(!showContext)}
          className="mt-3 text-[10px] font-medium text-[#2d9596] hover:text-[#7ab8c8] flex items-center gap-1 transition-colors bg-[#162030] border border-[#1e2d3d] px-2 py-1 rounded-md"
        >
          {showContext ? "Sembunyikan Konteks" : "Tampilkan Konteks Utuh"}
        </button>
      )}
    </div>
  );
};
