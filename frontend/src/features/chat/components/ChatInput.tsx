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
  placeholder = "Type your message...",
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
          className="w-full resize-none border border-gray-300 rounded-xl px-4 py-3 pr-12
                     text-gray-800 placeholder:text-gray-400
                     focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent
                     disabled:bg-gray-100 disabled:cursor-not-allowed
                     transition-all duration-150"
          style={{ minHeight: MIN_HEIGHT, maxHeight: MAX_HEIGHT }}
        />
      </div>

      <button
        type="button"
        onClick={handleSubmit}
        disabled={isDisabled || isInputEmpty}
        className="shrink-0 w-12 h-12 rounded-xl bg-blue-600 text-white
                   flex items-center justify-center
                   hover:bg-blue-700 active:bg-blue-800
                   disabled:bg-gray-300 disabled:cursor-not-allowed
                   transition-colors duration-150"
        aria-label="Send message"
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
