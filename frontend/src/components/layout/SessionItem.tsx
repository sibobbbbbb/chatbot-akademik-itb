import { MessageSquare } from 'lucide-react';
import type { ChatSession } from '@/features/chat/types';
import { formatSessionDate } from './formatSessionDate';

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
      className={`w-full flex items-start gap-3 p-3 rounded-xl text-left transition-colors
                  ${
                    isActive
                      ? 'bg-[#1e3a5f]/25 border border-[#1e3a5f]/40'
                      : 'hover:bg-[#162030] border border-transparent'
                  }`}
    >
      <MessageSquare
        size={18}
        className={isActive ? 'text-[#2d9596] shrink-0 mt-0.5' : 'text-[#5a7080] shrink-0 mt-0.5'}
      />
      <div className="flex-1 min-w-0">
        <p
          className={`text-sm font-medium truncate ${
            isActive ? 'text-[#2d9596]' : 'text-[#8a9bb0]'
          }`}
        >
          {session.title}
        </p>
        <p className="text-xs text-[#5a7080] mt-0.5">
          {formatSessionDate(session.updated_at)}
        </p>
      </div>
    </button>
  );
};
