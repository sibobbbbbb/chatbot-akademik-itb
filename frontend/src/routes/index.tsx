import { createBrowserRouter, Navigate } from "react-router-dom";
import { ProtectedRoute } from "@/components/guard/ProtectedRoute";
import { AdminRoute } from "@/components/guard/AdminRoute";
import { MainLayout } from "@/components/layout/MainLayout";
import { NotFound } from "@/components/NotFound";
import { LoginView } from "@/features/auth/components/LoginView";
import { ChatView } from "@/features/chat/components/ChatView";
import { SuperAdminRoute } from "@/components/guard/SuperAdminRoutes";

export const router = createBrowserRouter([
  {
    path: "/login",
    element: <LoginView />,
  },
  {
    // Protected routes for authenticated users
    element: <ProtectedRoute />,
    children: [
      {
        element: <MainLayout />,
        children: [
          { path: "/", element: <Navigate to="/chat" replace /> },
          { path: "/chat", element: <ChatView /> },
          { path: "/chat/:sessionId", element: <ChatView /> },
          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
  {
    // Admin-only routes
    element: <AdminRoute />,
    children: [],
  },
  {
    // Super admin-only routes
    element: <SuperAdminRoute />,
    children: [],
  },
  {
    // 404 for unauthenticated routes
    path: "*",
    element: <NotFound />,
  },
]);
