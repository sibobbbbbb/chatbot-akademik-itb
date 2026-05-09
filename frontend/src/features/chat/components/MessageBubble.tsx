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
        className={`w-full sm:max-w-[85%] md:max-w-[75%] px-5 py-3 ${
          isUser
            ? "bg-[#1e3a5f] text-white rounded-2xl rounded-tr-sm"
            : "bg-[#1a1a1a] border border-[#333333] text-[#e4e4e7] rounded-2xl rounded-tl-sm"
        }`}
      >
        {/* ── Message content ── */}
        {isStreaming ? (
          <TypingIndicator className="py-1" />
        ) : isUser ? (
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        ) : (
          <div
            className="prose prose-sm md:prose-base prose-invert max-w-none
                        prose-p:leading-relaxed prose-pre:bg-[#111111] prose-pre:text-[#e4e4e7]
                        prose-headings:text-white prose-strong:text-white prose-code:text-[#06b6d4]"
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
              isUser ? "text-[#93c5fd]/70" : "text-[#71717a]"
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
          <div className="mt-3 pt-3 border-t border-[#333333]">
            <button
              onClick={() => setSourcesExpanded((prev) => !prev)}
              className="flex items-center gap-1 text-xs font-medium text-[#06b6d4] hover:text-[#22d3ee] transition-colors"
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
                {message.sources!.map((source, idx) => (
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
  
  // Hanya tampilkan opsi Konteks Utuh untuk rujukan utama (100% Match)
  const hasContext = !!(source.previous_snippet || source.next_snippet) && matchPercentage === 100;

  // Helper untuk membuang tag internal agar nyaman dibaca user
  const cleanSnippet = (text: string) => {
    return text.replace(/\[Struktur Dokumen:.*?\]\s*/g, '').trim();
  };

  return (
    <div className="bg-[#111111] border border-[#333333] rounded-lg p-3">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-xs font-semibold text-[#e4e4e7] leading-snug">
            {source.document_name.split(' (')[0]}
          </p>
        </div>
      </div>
      
      <div className="mt-2.5 text-[11px] font-sans leading-relaxed text-justify">
        {showContext && source.previous_snippet && (
          <p className="text-[#71717a] mb-2 opacity-80 border-l-2 border-[#444444] pl-2.5">{cleanSnippet(source.previous_snippet)}</p>
        )}

        <p className={`text-[#a1a1aa] ${showContext ? 'text-[#e4e4e7] bg-[#1e3a5f]/20 p-2.5 rounded border-l-2 border-[#06b6d4]' : 'line-clamp-3'}`}>
          {cleanSnippet(source.snippet)}
        </p>

        {showContext && source.next_snippet && (
          <p className="text-[#71717a] mt-2 opacity-80 border-l-2 border-[#444444] pl-2.5">{cleanSnippet(source.next_snippet)}</p>
        )}
      </div>

      {hasContext && (
        <button
          onClick={() => setShowContext(!showContext)}
          className="mt-3 text-[10px] font-medium text-[#06b6d4] hover:text-[#22d3ee] flex items-center gap-1 transition-colors bg-[#1a1a1a] border border-[#333333] px-2 py-1 rounded-md"
        >
          {showContext ? "Sembunyikan Konteks" : "Tampilkan Konteks Utuh"}
        </button>
      )}
    </div>
  );
};
