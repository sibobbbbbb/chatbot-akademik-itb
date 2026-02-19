import { createBrowserRouter, Navigate } from 'react-router-dom';
import { ProtectedRoute } from '@/components/guard/ProtectedRoute';
import { MainLayout } from '@/components/layout/MainLayout';
import { LoginView } from '@/features/auth/components/LoginView';
import { ChatView } from '@/features/chat/components/ChatView';

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginView />,
  },
  {
    // Routes For Logged In Users
    element: <ProtectedRoute />,
    children: [
      {
        element: <MainLayout />,
        children: [
          { path: '/', element: <Navigate to="/chat" replace /> },
          { path: '/chat', element: <ChatView /> },
        ],
      },
    ],
  },
]);