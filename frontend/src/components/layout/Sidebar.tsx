import { useState } from "react";
import { useLocation } from "react-router-dom";
import {
  X,
  Plus,
  MessageSquare,
  FolderGit2,
  ShieldAlert,
  // LayoutDashboard,
  Database,
  UserRoundKey,
  ChevronDown,
} from "lucide-react";
import { useAuthUser } from "@/features/auth/api/auth";
import type { SidebarProps } from "@/features/chat/types";
import { APP_COLORS } from "@/utils/constants";
import { AdminMenuItem } from "./AdminMenuItem";
import { SessionItem } from "./SessionItem";
import { SidebarFooter } from "./SidebarFooter";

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
  const { data: user } = useAuthUser();
  const location = useLocation();

  const isOnAdminRoute =
    location.pathname.startsWith("/admin") ||
    location.pathname.startsWith("/super-admin");
  const [adminPanelOpen, setAdminPanelOpen] = useState(isOnAdminRoute);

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
                    ${isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}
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

        {/* --- SCROLLABLE AREA --- */}
        <div className="flex-1 overflow-y-auto px-3 pb-3">
          {/* ADMIN Menu */}
          {user?.is_admin && (
            <div className="mb-4">
              {/* Toggle Header */}
              <button
                onClick={() => setAdminPanelOpen((prev) => !prev)}
                className="w-full flex items-center justify-between px-2 py-1.5 rounded-lg
                           hover:bg-gray-50 transition-colors group"
              >
                <p className="text-xs font-medium text-gray-400 uppercase tracking-wide">
                  Admin Panel
                </p>
                <ChevronDown
                  size={14}
                  className={`text-gray-400 transition-transform duration-200 group-hover:text-gray-500
                    ${adminPanelOpen ? "rotate-180" : "rotate-0"}`}
                />
              </button>

              {/* Collapsible Menu Items */}
              <div
                className={`overflow-hidden transition-all duration-200 ease-in-out
                  ${adminPanelOpen ? "max-h-64 opacity-100 mt-1" : "max-h-0 opacity-0"}`}
              >
                {" "}
                <div className="space-y-1">
                  {/* <AdminMenuItem
                  to="/admin"
                  icon={<LayoutDashboard size={18} />}
                  label="Dashboard"
                  isActive={location.pathname === "/admin"}
                /> */}

                  <AdminMenuItem
                    to="/admin/documents"
                    icon={<FolderGit2 size={18} />}
                    label="Document Management"
                    isActive={location.pathname.startsWith("/admin/documents")}
                  />

                  <AdminMenuItem
                    to="/admin/indexing"
                    icon={<Database size={18} />}
                    label="Monitor AI"
                    isActive={location.pathname.startsWith("/admin/indexing")}
                  />

                  <AdminMenuItem
                    to="/admin/audit-logs"
                    icon={<ShieldAlert size={18} />}
                    label="Audit Logs"
                    isActive={location.pathname.startsWith("/admin/audit-logs")}
                  />

                  {/* MENU SUPER ADMIN */}
                  {user?.is_super_admin && (
                    <AdminMenuItem
                      to="/super-admin"
                      icon={<UserRoundKey size={18} />}
                      label="Admin Management"
                      isActive={location.pathname.startsWith("/super-admin")}
                    />
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Chat Sessions List */}
          {sessions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center border-t border-gray-100 pt-8">
              <MessageSquare size={32} className="text-gray-300 mb-2" />
              <p className="text-sm text-gray-400">No conversations yet</p>
              <p className="text-xs text-gray-300 mt-1">
                Start a new chat to begin
              </p>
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
                  isActive={
                    session.id === currentSessionId &&
                    location.pathname.startsWith("/chat")
                  }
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
