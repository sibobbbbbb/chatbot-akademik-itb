import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChevronDown, ChevronUp, Sparkles } from "lucide-react";
import { TypingIndicator } from "./TypingIndicator";
import type { MessageBubbleProps } from "../types";

export const MessageBubble = ({ message, isStreaming }: MessageBubbleProps) => {
  const isUser = message.sender === "user";
  const [sourcesExpanded, setSourcesExpanded] = useState(false);

  const hasSources =
    !isUser && !isStreaming && message.sources && message.sources.length > 0;

  // ── User message: neutral right-aligned bubble ──
  if (isUser) {
    return (
      <div className="flex w-full justify-end">
        <div className="max-w-[85%] sm:max-w-[75%] px-4 py-2.5 bg-[#ececec] text-[#0d0d0d] rounded-3xl">
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        </div>
      </div>
    );
  }

  // ── Assistant message: plain text, no bubble ──
  return (
    <div className="flex w-full gap-3">
      <Sparkles size={18} strokeWidth={1.75} className="shrink-0 mt-1" style={{ color: "#8a6d1f" }} />
      <div className="min-w-0 flex-1">
        {isStreaming ? (
          <div className="flex items-center gap-2 py-1">
            <span className="text-xs text-[#9ca3af]">Bot sedang memproses...</span>
            <TypingIndicator />
          </div>
        ) : (
          <div
            className="prose prose-sm md:prose-base max-w-none
                        prose-p:leading-relaxed prose-pre:bg-[#f4f4f4] prose-pre:text-[#0d0d0d]
                        prose-headings:text-[#0d0d0d] prose-strong:text-[#0d0d0d] prose-code:text-[#0d0d0d]"
          >
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}

        {/* ── Sources panel ── */}
        {hasSources && (
          <div data-testid="source-document-panel" className="mt-3 pt-3 border-t border-[#e3e3e3]">
            <button
              onClick={() => setSourcesExpanded((prev) => !prev)}
              className="flex items-center gap-1 text-xs font-medium text-[#0d0d0d] hover:text-black transition-colors underline decoration-[#d1d5db] underline-offset-2"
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
    <div data-testid="source-document-item" className="bg-[#f9f9f9] border border-[#e3e3e3] rounded-lg p-3">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-xs font-semibold text-[#0d0d0d] leading-snug">
            {source.document_name.split(' (')[0]}
          </p>
        </div>
      </div>

      <div className="mt-2.5 text-[11px] font-sans leading-relaxed text-justify">
        {showContext && source.previous_snippet && (
          <p className="text-[#9ca3af] mb-2 opacity-80 border-l-2 border-[#e3e3e3] pl-2.5">{cleanSnippet(source.previous_snippet)}</p>
        )}

        <p className={`text-[#6b7280] ${showContext ? 'text-[#0d0d0d] bg-black/5 p-2.5 rounded border-l-2 border-[#9ca3af]' : 'line-clamp-3'}`}>
          {cleanSnippet(source.snippet)}
        </p>

        {showContext && source.next_snippet && (
          <p className="text-[#9ca3af] mt-2 opacity-80 border-l-2 border-[#e3e3e3] pl-2.5">{cleanSnippet(source.next_snippet)}</p>
        )}
      </div>

      {hasContext && (
        <button
          onClick={() => setShowContext(!showContext)}
          className="mt-3 text-[10px] font-medium text-[#374151] hover:text-[#0d0d0d] flex items-center gap-1 transition-colors bg-white border border-[#e3e3e3] px-2 py-1 rounded-md"
        >
          {showContext ? "Sembunyikan Konteks" : "Tampilkan Konteks Utuh"}
        </button>
      )}
    </div>
  );
};
