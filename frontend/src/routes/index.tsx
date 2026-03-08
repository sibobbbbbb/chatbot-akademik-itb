import { createBrowserRouter, Navigate } from "react-router-dom";

import { ProtectedRoute } from "@/components/guard/ProtectedRoute";
import { AdminRoute } from "@/components/guard/AdminRoute";
import { SuperAdminRoute } from "@/components/guard/SuperAdminRoutes";

import { MainLayout } from "@/components/layout/MainLayout";
import { NotFound } from "@/components/NotFound";

import { LoginView } from "@/features/auth/components/LoginView";
import { ChatView } from "@/features/chat/components/ChatView";
import { DocumentManagementView } from "@/features/admin/components/DocumentManagementView";
import { IndexingMonitorView } from "@/features/admin/components/IndexingMonitorView";
import { AuditLogView } from "@/features/admin/components/AuditLogView";
import { AdminManagementView } from "@/features/admin/components/AdminManagementView";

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
          // --- CHAT ROUTES ---
          { path: "/", element: <Navigate to="/chat" replace /> },
          { path: "/chat", element: <ChatView /> },
          { path: "/chat/:sessionId", element: <ChatView /> },

          // --- ADMIN ROUTES ---
          {
            element: <AdminRoute />,
            children: [
              // { path: "/admin", element: (<div className="p-8"> Dashboard Admin (Not Implemented Yet) </div>) },
              { path: "/admin/documents", element: <DocumentManagementView /> },
              { path: "/admin/indexing", element: <IndexingMonitorView /> },
              { path: "/admin/audit-logs", element: <AuditLogView /> },
            ],
          },

          // --- SUPER ADMIN ROUTES ---
          {
            element: <SuperAdminRoute />,
            children: [
              { path: "/super-admin", element: <AdminManagementView /> },
            ],
          },

          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
  {
    path: "*",
    element: <NotFound />,
  },
]);
