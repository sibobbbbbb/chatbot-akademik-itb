import { X, Plus, MessageSquare, LogOut, User } from 'lucide-react';
import { useAuthUser, useLogout } from '@/features/auth/api/auth';
import type { SidebarProps, ChatSession } from '@/features/chat/types';
import { APP_COLORS } from '@/utils/constants';

/**
 * Sidebar component
 */
export const Sidebar = ({
  isOpen,
  onClose,
  sessions,
  currentSessionId,
  onNewChat,
  onSelectSession,
}: SidebarProps) => {
  return (
    <>
      {/* Mobile Overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden transition-opacity duration-300"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-50 w-72
                    bg-white border-r border-gray-200 flex flex-col
                    transform transition-transform duration-300 ease-in-out
                    ${isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}
      >
        {/* Header */}
        <div className="p-4 border-b border-gray-100">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
              >
                <span className="text-white font-bold text-lg">ITB</span>
              </div>
              <div>
                <h1
                  className="font-bold text-gray-900"
                  style={{ color: APP_COLORS.ITB_NAVY }}
                >
                  ITB Chatbot
                </h1>
                <p className="text-xs text-gray-500">RAG & Local LLM</p>
              </div>
            </div>

            {/* Mobile close button */}
            <button
              onClick={onClose}
              className="lg:hidden p-2 rounded-lg hover:bg-gray-100 transition-colors"
              aria-label="Close sidebar"
            >
              <X size={20} className="text-gray-500" />
            </button>
          </div>
        </div>

        {/* New Chat Button */}
        <div className="p-3">
          <button
            onClick={onNewChat}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5
                       rounded-xl text-white font-medium
                       transition-all duration-200
                       hover:shadow-md active:scale-[0.98]"
            style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
          >
            <Plus size={18} />
            <span>New Chat</span>
          </button>
        </div>

        {/* Chat Sessions List */}
        <div className="flex-1 overflow-y-auto px-3 pb-3">
          {sessions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <MessageSquare size={32} className="text-gray-300 mb-2" />
              <p className="text-sm text-gray-400">No conversations yet</p>
              <p className="text-xs text-gray-300 mt-1">Start a new chat to begin</p>
            </div>
          ) : (
            <div className="space-y-1">
              <p className="text-xs font-medium text-gray-400 uppercase tracking-wide px-2 mb-2">
                Recent Chats
              </p>
              {sessions.map((session) => (
                <SessionItem
                  key={session.id}
                  session={session}
                  isActive={session.id === currentSessionId}
                  onClick={() => onSelectSession(session.id)}
                />
              ))}
            </div>
          )}
        </div>

        {/* User Profile Section at bottom */}
        <SidebarFooter />
      </aside>
    </>
  );
};

// Session item component
const SessionItem = ({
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

// Footer with user profile and logout
const SidebarFooter = () => {
  const { data: user } = useAuthUser();

  return (
    <div className="p-3 border-t border-gray-100 bg-gray-50/50">
      <div className="flex items-center gap-3 p-2 rounded-xl bg-white border border-gray-100">
        <div
          className="w-10 h-10 rounded-full flex items-center justify-center shrink-0"
          style={{ backgroundColor: `${APP_COLORS.ITB_GOLD}20` }}
        >
          <User size={20} style={{ color: APP_COLORS.ITB_NAVY }} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-800 truncate">
            {user?.full_name || 'Loading...'}
          </p>
          <p className="text-xs text-gray-500 truncate">
            {user?.identity_number} •{' '}
            <span className="capitalize">{user?.role}</span>
          </p>
        </div>
      </div>
      <LogoutButton />
    </div>
  );
};

// Logout button component
const LogoutButton = () => {
  const { mutate: logout, isPending } = useLogout();

  return (
    <button
      onClick={() => logout()}
      disabled={isPending}
      className="w-full mt-2 flex items-center justify-center gap-2 px-4 py-2.5
                 rounded-xl bg-red-50 text-red-600 font-medium
                 hover:bg-red-100 active:bg-red-200
                 disabled:opacity-50 disabled:cursor-not-allowed
                 transition-colors duration-150"
    >
      <LogOut size={16} />
      <span>{isPending ? 'Logging out...' : 'Logout'}</span>
    </button>
  );
};

// Helper to format session dates
const formatSessionDate = (dateStr: string): string => {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) {
    return 'Today';
  } else if (diffDays === 1) {
    return 'Yesterday';
  } else if (diffDays < 7) {
    return `${diffDays} days ago`;
  } else {
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  }
};