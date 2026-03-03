import { useState, useCallback } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { Sidebar } from './Sidebar';
import { APP_COLORS } from '@/utils/constants';
import { useChatSessions } from '@/features/chat/api/sessions';

/**
 * Main layout component
 */
export const MainLayout = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { data: sessionData, isLoading } = useChatSessions();
  const sessions = sessionData?.sessions || [];

  // Get current session ID from URL
  const pathParts = location.pathname.split('/');
  const currentSessionId = pathParts.length > 2 && pathParts[1] === 'chat' ? pathParts[2] : undefined;

  const handleNewChat = useCallback(() => {
    setSidebarOpen(false);
    navigate('/chat');
  }, [navigate]);

  const handleSelectSession = useCallback((sessionId: string) => {
    setSidebarOpen(false);
    navigate(`/chat/${sessionId}`);
  }, [navigate]);

  const handleCloseSidebar = useCallback(() => {
    setSidebarOpen(false);
  }, []);

  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* Sidebar */}
      <Sidebar
        isOpen={sidebarOpen}
        onClose={handleCloseSidebar}
        sessions={isLoading ? [] : sessions}
        currentSessionId={currentSessionId}
        onNewChat={handleNewChat}
        onSelectSession={handleSelectSession}
      />

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden min-w-0">
        {/* Mobile Header with Hamburger */}
        <header className="lg:hidden flex items-center gap-3 px-4 py-3 bg-white border-b border-gray-200">
          <button
            onClick={() => setSidebarOpen(true)}
            className="p-2 rounded-lg hover:bg-gray-100 transition-colors"
            aria-label="Open menu"
          >
            <Menu size={24} className="text-gray-600" />
          </button>
          <h1
            className="font-bold text-lg"
            style={{ color: APP_COLORS.ITB_NAVY }}
          >
            ITB Chatbot
          </h1>
        </header>

        {/* Page Content */}
        <Outlet />
      </main>
    </div>
  );
};