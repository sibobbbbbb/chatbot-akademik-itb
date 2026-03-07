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
                      ? 'bg-blue-50 border border-blue-100'
                      : 'hover:bg-gray-50 border border-transparent'
                  }`}
    >
      <MessageSquare
        size={18}
        className={isActive ? 'text-blue-600 shrink-0 mt-0.5' : 'text-gray-400 shrink-0 mt-0.5'}
      />
      <div className="flex-1 min-w-0">
        <p
          className={`text-sm font-medium truncate ${
            isActive ? 'text-blue-700' : 'text-gray-700'
          }`}
        >
          {session.title}
        </p>
        <p className="text-xs text-gray-400 mt-0.5">
          {formatSessionDate(session.updated_at)}
        </p>
      </div>
    </button>
  );
};
