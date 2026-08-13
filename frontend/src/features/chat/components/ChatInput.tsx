import {
  useState,
  useRef,
  useEffect,
  useCallback,
  type KeyboardEvent,
} from "react";
import { Send } from "lucide-react";
import type { ChatInputProps } from "@/features/chat/types";
import { useI18n } from "@/lib/i18n-context";

const MIN_HEIGHT = 24;
const MAX_HEIGHT = 200;

/**
 * Chat Input component
 */
export const ChatInput = ({
  onSend,
  isLoading = false,
  disabled = false,
  placeholder,
}: ChatInputProps) => {
  const { t } = useI18n();
  const [message, setMessage] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea based on content
  const adjustHeight = useCallback(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;

    // Reset to min height to get accurate scrollHeight
    textarea.style.height = `${MIN_HEIGHT}px`;
    const newHeight = Math.min(textarea.scrollHeight, MAX_HEIGHT);
    textarea.style.height = `${newHeight}px`;
  }, []);

  useEffect(() => {
    adjustHeight();
  }, [message, adjustHeight]);

  // Focus input 
  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  const handleSubmit = useCallback(() => {
    const trimmed = message.trim();
    if (!trimmed || isLoading || disabled) return;

    onSend(trimmed);
    setMessage("");
    // Reset height after sending
    if (textareaRef.current) {
      textareaRef.current.style.height = `${MIN_HEIGHT}px`;
    }
  }, [message, isLoading, disabled, onSend]);

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const isInputEmpty = message.trim().length === 0;
  const isDisabled = disabled || isLoading;

  return (
    <div
      className="flex items-end gap-2 w-full bg-subtle rounded-3xl pl-5 pr-2.5 py-2.5
                 border border-transparent focus-within:border-border-strong focus-within:bg-background
                 focus-within:shadow-sm transition-colors"
    >
      <textarea
        ref={textareaRef}
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={placeholder ?? t("chat.inputFallback")}
        disabled={isDisabled}
        rows={1}
        data-testid="chat-input"
        className="chat-textarea flex-1 resize-none bg-transparent text-[15px] text-foreground placeholder:text-faint-foreground
                   focus:outline-none disabled:opacity-50 disabled:cursor-not-allowed
                   py-1.5 leading-6"
        style={{ minHeight: MIN_HEIGHT, maxHeight: MAX_HEIGHT }}
      />

      <button
        type="button"
        onClick={handleSubmit}
        disabled={isDisabled || isInputEmpty}
        data-testid="chat-submit-button"
        className="shrink-0 w-9 h-9 rounded-full flex items-center justify-center
                   bg-itb text-white dark:text-[#10233f]
                   disabled:bg-black/10 dark:disabled:bg-white/10
                   disabled:text-faint-foreground dark:disabled:text-faint-foreground
                   active:scale-95 transition-all duration-150"
        aria-label={t("chat.send")}
      >
        <Send size={17} strokeWidth={2.25} />
      </button>
    </div>
  );
};
