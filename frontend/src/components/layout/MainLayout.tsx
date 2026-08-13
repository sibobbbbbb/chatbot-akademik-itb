import { useState, useCallback, useEffect } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { Sidebar } from './Sidebar';
import { useChatSessions } from '@/features/chat/api/sessions';
import { ChatStreamProvider } from '@/features/chat/api/ChatStreamProvider';

/**
 * Main layout component
 */
export const MainLayout = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const { data: sessionData, isLoading } = useChatSessions();
  const sessions = sessionData?.sessions || [];

  // Get current session ID from URL
  const pathParts = location.pathname.split('/');
  const currentSessionId = pathParts.length > 2 && pathParts[1] === 'chat' ? pathParts[2] : undefined;

  useEffect(() => {
    const handleUnauthorized = () => {
      queryClient.clear();
      navigate('/login', { replace: true });
    };
    window.addEventListener('auth:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized);
  }, [navigate, queryClient]);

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
    <ChatStreamProvider currentSessionId={currentSessionId}>
    <div className="flex h-screen bg-background overflow-hidden">
      {/* Sidebar */}
      <Sidebar
        isOpen={sidebarOpen}
        onClose={handleCloseSidebar}
        sessions={isLoading ? [] : sessions}
        currentSessionId={currentSessionId}
        onNewChat={handleNewChat}
        onSelectSession={handleSelectSession}
        isCollapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
      />

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden min-w-0">
        {/* Mobile Header — only for non-chat pages (admin, etc.) that have no own header */}
        {!location.pathname.startsWith("/chat") && (
          <header className="lg:hidden flex items-center gap-3 px-4 py-3 bg-surface border-b border-border">
            <button
              onClick={() => setSidebarOpen(true)}
              className="p-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
              aria-label="Open menu"
            >
              <Menu size={24} className="text-muted-foreground" />
            </button>
            <h1 className="font-semibold text-lg text-foreground">ITB Chatbot</h1>
          </header>
        )}

        {/* Page Content — openSidebar available via useOutletContext */}
        <Outlet context={{ openSidebar: () => setSidebarOpen(true) }} />
      </main>
    </div>
    </ChatStreamProvider>
  );
};