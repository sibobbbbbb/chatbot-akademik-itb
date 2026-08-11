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
                      ? 'bg-[#ececec]'
                      : 'hover:bg-black/5'
                  }`}
    >
      <p
        className={`text-sm truncate ${
          isActive ? 'text-[#0d0d0d] font-medium' : 'text-[#3f3f46]'
        }`}
      >
        {session.title}
      </p>
    </button>
  );
};
