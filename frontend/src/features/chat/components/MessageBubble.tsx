import { useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChevronDown, ChevronUp } from "lucide-react";
import { TypingIndicator } from "./TypingIndicator";
import type { MessageBubbleProps, Source } from "../types";
import { useI18n } from "@/lib/i18n-context";

export const MessageBubble = ({ message, isStreaming }: MessageBubbleProps) => {
  const { t } = useI18n();
  const isUser = message.sender === "user";
  const [sourcesExpanded, setSourcesExpanded] = useState(false);

  // Retrieval returns one entry per matched chunk, so a single regulation can
  // appear dozens of times. Readers care which documents back the answer, not
  // which fragments — collapse to one entry per document, keeping its best match.
  const citedDocuments = useMemo(() => {
    const bestPerDocument = new Map<string, Source>();
    for (const source of message.sources ?? []) {
      const title = source.document_name.split(" (")[0];
      const existing = bestPerDocument.get(title);
      if (!existing || source.similarity_score > existing.similarity_score) {
        bestPerDocument.set(title, source);
      }
    }
    return [...bestPerDocument.values()].sort(
      (a, b) => b.similarity_score - a.similarity_score,
    );
  }, [message.sources]);

  const hasSources = !isUser && !isStreaming && citedDocuments.length > 0;

  // ── User message: neutral right-aligned bubble ──
  if (isUser) {
    return (
      <div className="flex w-full justify-end">
        <div className="max-w-[85%] sm:max-w-[75%] px-4 py-2.5 bg-bubble text-foreground rounded-3xl">
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        </div>
      </div>
    );
  }

  // ── Assistant message: plain text, full measure, no avatar or bubble ──
  return (
    <div className="w-full">
      {isStreaming ? (
        <TypingIndicator />
      ) : (
        <div className="prose prose-sm md:prose-base max-w-none prose-p:leading-relaxed">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        </div>
      )}

      {hasSources && (
        <div data-testid="source-document-panel" className="mt-5">
          <button
            onClick={() => setSourcesExpanded((prev) => !prev)}
            className="flex items-center gap-1.5 text-[11px] font-medium uppercase
                       tracking-[0.14em] text-faint-foreground hover:text-foreground
                       transition-colors"
          >
            {t("chat.sources")}
            <span className="tabular-nums">({citedDocuments.length})</span>
            {sourcesExpanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          </button>

          {sourcesExpanded && (
            <div className="mt-4 space-y-5">
              {citedDocuments.map((source, idx) => (
                <SourceItem key={idx} source={source} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const SourceItem = ({ source }: { source: Source }) => {
  const { t } = useI18n();
  const [showContext, setShowContext] = useState(false);
  const matchPercentage = Math.round(source.similarity_score * 100);

  const hasContext =
    !!(source.previous_snippet || source.next_snippet) && matchPercentage === 100;

  const cleanSnippet = (text: string) =>
    text.replace(/\[Struktur Dokumen:.*?\]\s*/g, "").trim();

  return (
    <div
      data-testid="source-document-item"
      className="border-l-2 border-itb pl-4"
    >
      <p className="text-[13px] font-medium text-itb leading-snug">
        {source.document_name.split(" (")[0]}
      </p>

      <div className="mt-2 text-[13px] leading-relaxed text-muted-foreground">
        {showContext && source.previous_snippet && (
          <p className="mb-2 text-faint-foreground">
            {cleanSnippet(source.previous_snippet)}
          </p>
        )}

        <p className={showContext ? "text-foreground" : "line-clamp-3"}>
          {cleanSnippet(source.snippet)}
        </p>

        {showContext && source.next_snippet && (
          <p className="mt-2 text-faint-foreground">
            {cleanSnippet(source.next_snippet)}
          </p>
        )}
      </div>

      {hasContext && (
        <button
          onClick={() => setShowContext(!showContext)}
          className="mt-2.5 text-xs text-muted-foreground hover:text-foreground
                     underline underline-offset-2 decoration-border-strong transition-colors"
        >
          {showContext ? t("chat.hideContext") : t("chat.showContext")}
        </button>
      )}
    </div>
  );
};
