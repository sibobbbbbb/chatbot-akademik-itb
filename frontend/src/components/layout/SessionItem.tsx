import type { ChatSession } from '@/features/chat/types';

export const SessionItem = ({
  session,
  isActive,
  onClick,
}: {
  session: ChatSession;
  isActive: boolean;
  onClick: () => void;
}) => {
  return (
    <button
      onClick={onClick}
      data-testid="chat-history-item"
      className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-left transition-colors
                  ${
                    isActive
                      ? 'bg-bubble'
                      : 'hover:bg-black/5 dark:hover:bg-white/5'
                  }`}
    >
      <p
        className={`text-sm truncate ${
          isActive ? 'text-foreground font-medium' : 'text-foreground-secondary'
        }`}
      >
        {session.title}
      </p>
    </button>
  );
};
