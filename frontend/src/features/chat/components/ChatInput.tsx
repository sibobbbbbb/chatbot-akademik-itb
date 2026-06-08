import {
  useState,
  useRef,
  useEffect,
  useCallback,
  type KeyboardEvent,
} from "react";
import { Send } from "lucide-react";
import type { ChatInputProps } from "@/features/chat/types";

const MIN_HEIGHT = 48;
const MAX_HEIGHT = 200;

/**
 * Chat Input component
 */
export const ChatInput = ({
  onSend,
  isLoading = false,
  disabled = false,
  placeholder = "Ketik pesan Anda...",
}: ChatInputProps) => {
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
    <div className="flex items-end gap-3 w-full">
      <div className="relative flex-1">
        <textarea
          ref={textareaRef}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={isDisabled}
          rows={1}
          data-testid="chat-input"
          className="w-full resize-none border border-[#1e2d3d] rounded-xl px-4 py-3 pr-12
                     bg-[#162030] text-[#c8c0b4] placeholder:text-[#5a7080]
                     focus:outline-none focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596]
                     disabled:opacity-50 disabled:cursor-not-allowed
                     transition-all duration-150"
          style={{ minHeight: MIN_HEIGHT, maxHeight: MAX_HEIGHT }}
        />
      </div>

      <button
        type="button"
        onClick={handleSubmit}
        disabled={isDisabled || isInputEmpty}
        data-testid="chat-submit-button"
        className="shrink-0 w-12 h-12 rounded-xl bg-[#1e3a5f] text-white
                   flex items-center justify-center
                   hover:bg-[#1e3a5f]/80 active:scale-95
                   disabled:opacity-40 disabled:cursor-not-allowed
                   transition-all duration-150"
        aria-label="Kirim pesan"
      >
        <Send
          size={20}
          className={`transition-transform duration-150 ${
            !isDisabled && !isInputEmpty ? "group-hover:translate-x-0.5" : ""
          }`}
        />
      </button>
    </div>
  );
};
