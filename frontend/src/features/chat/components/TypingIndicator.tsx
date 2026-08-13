import type { TypingIndicatorProps } from '@/features/chat/types';
import { useI18n } from '@/lib/i18n-context';

/**
 * Typing Indicator component
 */
export const TypingIndicator = ({ className = '' }: TypingIndicatorProps) => {
  const { t } = useI18n();
  return (
    <div
      className={`inline-flex items-center gap-1.5 py-1 ${className}`}
      role="status"
      aria-label={t("chat.preparing")}
    >
      <span className="w-1.5 h-1.5 bg-faint-foreground rounded-full typing-dot" />
      <span className="w-1.5 h-1.5 bg-faint-foreground rounded-full typing-dot" />
      <span className="w-1.5 h-1.5 bg-faint-foreground rounded-full typing-dot" />
    </div>
  );
};
