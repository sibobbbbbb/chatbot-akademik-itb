import type { TypingIndicatorProps } from '@/features/chat/types';

/**
 * Typing Indicator component
 */
export const TypingIndicator = ({ className = '' }: TypingIndicatorProps) => {
  return (
    <div
      className={`inline-flex items-center gap-1 px-1 ${className}`}
      aria-label="Bot is typing"
    >
      <span className="w-2 h-2 bg-[#06b6d4] rounded-full typing-dot" />
      <span className="w-2 h-2 bg-[#06b6d4] rounded-full typing-dot" />
      <span className="w-2 h-2 bg-[#06b6d4] rounded-full typing-dot" />
    </div>
  );
};