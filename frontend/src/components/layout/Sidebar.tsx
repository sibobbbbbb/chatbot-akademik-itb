import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  X,
  Plus,
  MessageSquare,
  FolderGit2,
  ShieldAlert,
  Database,
  UserRoundKey,
  ChevronDown,
  PanelLeftClose,
  PanelLeftOpen,
  User,
} from "lucide-react";
import { useAuthUser } from "@/features/auth/api/auth";
import type { SidebarProps, ChatSession } from "@/features/chat/types";
import { APP_COLORS } from "@/utils/constants";
import { AdminMenuItem } from "./AdminMenuItem";
import { SessionItem } from "./SessionItem";
import { SidebarFooter } from "./SidebarFooter";
import { LogoutButton } from "./LogoutButton";
import logoItb from "@/assets/itb.svg";

const groupSessionsByDate = (sessions: ChatSession[]) => {
  const todayStart = new Date();
  todayStart.setHours(0, 0, 0, 0);
  const yesterdayStart = new Date(todayStart);
  yesterdayStart.setDate(yesterdayStart.getDate() - 1);
  const sevenDaysStart = new Date(todayStart);
  sevenDaysStart.setDate(sevenDaysStart.getDate() - 7);
  const thirtyDaysStart = new Date(todayStart);
  thirtyDaysStart.setDate(thirtyDaysStart.getDate() - 30);

  const groups: { label: string; items: ChatSession[] }[] = [
    { label: "Today", items: [] },
    { label: "Yesterday", items: [] },
    { label: "Last 7 Days", items: [] },
    { label: "Last 30 Days", items: [] },
    { label: "Older", items: [] },
  ];

  for (const s of sessions) {
    const d = new Date(s.updated_at);
    if (d >= todayStart) groups[0].items.push(s);
    else if (d >= yesterdayStart) groups[1].items.push(s);
    else if (d >= sevenDaysStart) groups[2].items.push(s);
    else if (d >= thirtyDaysStart) groups[3].items.push(s);
    else groups[4].items.push(s);
  }

  return groups.filter((g) => g.items.length > 0);
};

const AdminMenuIconItem = ({
  to,
  icon,
  label,
  isActive,
}: {
  to: string;
  icon: React.ReactNode;
  label: string;
  isActive: boolean;
}) => (
  <Link
    to={to}
    title={label}
    className={`w-10 h-10 rounded-xl flex items-center justify-center transition-colors
      ${
        isActive
          ? "bg-[#1e3a5f]/25 border border-[#1e3a5f]/40 text-[#2d9596]"
          : "text-[#5a7080] hover:bg-[#162030] border border-transparent"
      }`}
  >
    {icon}
  </Link>
);

const CollapsedFooter = () => {
  const { data: user } = useAuthUser();
  return (
    <div className="p-3 border-t border-[#192435] flex flex-col items-center gap-2 shrink-0">
      <div
        className="w-10 h-10 rounded-full flex items-center justify-center"
        title={user?.full_name}
        style={{ backgroundColor: `${APP_COLORS.ITB_GOLD}20` }}
      >
        <User size={18} style={{ color: APP_COLORS.ITB_GOLD }} />
      </div>
      <LogoutButton iconOnly />
    </div>
  );
};

export const Sidebar = ({
  isOpen,
  onClose,
  sessions,
  currentSessionId,
  onNewChat,
  onSelectSession,
  isCollapsed = false,
  onToggleCollapse,
}: SidebarProps) => {
  const { data: user } = useAuthUser();
  const location = useLocation();

  const isOnAdminRoute =
    location.pathname.startsWith("/admin") ||
    location.pathname.startsWith("/super-admin");
  const [adminPanelOpen, setAdminPanelOpen] = useState(isOnAdminRoute);

  const sessionGroups = groupSessionsByDate(sessions);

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
        className={`fixed lg:static inset-y-0 left-0 z-50 flex flex-col
                    bg-[#111822] border-r border-[#192435]
                    transform transition-all duration-300 ease-in-out
                    ${isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}
                    ${isCollapsed ? "lg:w-16 w-72" : "w-72"}`}
      >
        {/* Header */}
        <div className="p-4 border-b border-[#192435] shrink-0">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-3 min-w-0">
              {/* LOGO ITB */}
              <img src={logoItb} alt="Logo ITB" className="w-10 h-10" />
              {!isCollapsed && (
                <div className="min-w-0 overflow-hidden">
                  <h1 className="font-bold text-white whitespace-nowrap">
                    Chatbot Akademik
                  </h1>
                </div>
              )}
            </div>

            <div className="flex items-center gap-1 shrink-0">
              {/* Desktop collapse toggle */}
              {onToggleCollapse && (
                <button
                  onClick={onToggleCollapse}
                  className="hidden lg:flex p-1.5 rounded-lg hover:bg-[#162030] transition-colors"
                  aria-label={isCollapsed ? "Perluas sidebar" : "Ciutkan sidebar"}
                  title={isCollapsed ? "Perluas sidebar" : "Ciutkan sidebar"}
                >
                  {isCollapsed ? (
                    <PanelLeftOpen size={16} className="text-[#5a7080]" />
                  ) : (
                    <PanelLeftClose size={16} className="text-[#5a7080]" />
                  )}
                </button>
              )}

              {/* Mobile close button */}
              <button
                onClick={onClose}
                className="lg:hidden p-2 rounded-lg hover:bg-[#162030] transition-colors"
                aria-label="Tutup sidebar"
              >
                <X size={20} className="text-[#5a7080]" />
              </button>
            </div>
          </div>
        </div>

        {/* New Chat Button */}
        <div
          className={`p-3 shrink-0 ${
            isCollapsed ? "flex justify-center" : ""
          }`}
        >
          <button
            onClick={onNewChat}
            title={isCollapsed ? "Chat Baru" : undefined}
            className={`flex items-center justify-center gap-2 rounded-xl text-white font-medium
                       transition-all duration-200 hover:brightness-110 active:scale-[0.98]
                       ${isCollapsed ? "w-10 h-10" : "w-full px-4 py-2.5"}`}
            style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
          >
            <Plus size={18} />
            {!isCollapsed && <span>Chat Baru</span>}
          </button>
        </div>

        {/* --- SCROLLABLE AREA --- */}
        <div className="flex-1 overflow-y-auto px-3 pb-3">
          {/* ADMIN Menu */}
          {user?.is_admin && (
            <div className="mb-4">
              {isCollapsed ? (
                <div className="flex flex-col items-center gap-1">
                  <AdminMenuIconItem
                    to="/admin/documents"
                    icon={<FolderGit2 size={18} />}
                    label="Document Management"
                    isActive={location.pathname.startsWith("/admin/documents")}
                  />
                  <AdminMenuIconItem
                    to="/admin/indexing"
                    icon={<Database size={18} />}
                    label="Monitor AI"
                    isActive={location.pathname.startsWith("/admin/indexing")}
                  />
                  <AdminMenuIconItem
                    to="/admin/audit-logs"
                    icon={<ShieldAlert size={18} />}
                    label="Audit Logs"
                    isActive={location.pathname.startsWith("/admin/audit-logs")}
                  />
                  {user?.is_super_admin && (
                    <AdminMenuIconItem
                      to="/super-admin"
                      icon={<UserRoundKey size={18} />}
                      label="Admin Management"
                      isActive={location.pathname.startsWith("/super-admin")}
                    />
                  )}
                  <div className="w-full border-t border-[#192435] my-1" />
                </div>
              ) : (
                <>
                  <button
                    onClick={() => setAdminPanelOpen((prev) => !prev)}
                    className="w-full flex items-center justify-between px-2 py-1.5 rounded-lg
                               hover:bg-[#162030] transition-colors group"
                  >
                    <p className="text-xs font-medium text-[#5a7080] uppercase tracking-wide">
                      Panel Admin
                    </p>
                    <ChevronDown
                      size={14}
                      className={`text-[#5a7080] transition-transform duration-200 group-hover:text-[#8a9bb0]
                        ${adminPanelOpen ? "rotate-180" : "rotate-0"}`}
                    />
                  </button>

                  <div
                    className={`overflow-hidden transition-all duration-200 ease-in-out
                      ${
                        adminPanelOpen
                          ? "max-h-64 opacity-100 mt-1"
                          : "max-h-0 opacity-0"
                      }`}
                  >
                    <div className="space-y-1">
                      <AdminMenuItem
                        to="/admin/documents"
                        icon={<FolderGit2 size={18} />}
                        label="Document Management"
                        isActive={location.pathname.startsWith(
                          "/admin/documents"
                        )}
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
                        isActive={location.pathname.startsWith(
                          "/admin/audit-logs"
                        )}
                      />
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
                </>
              )}
            </div>
          )}

          {/* Chat Sessions List */}
          {sessions.length === 0 ? (
            <div
              className={`flex flex-col items-center justify-center py-8 text-center
                border-t border-[#192435] pt-8
                ${isCollapsed ? "hidden lg:flex" : ""}`}
            >
              <MessageSquare size={32} className="text-[#2a3d50] mb-2" />
              {!isCollapsed && (
                <>
                  <p className="text-sm text-[#5a7080]">Belum ada percakapan</p>
                  <p className="text-xs text-[#3a4d5e] mt-1">
                    Mulai chat baru untuk memulai
                  </p>
                </>
              )}
            </div>
          ) : isCollapsed ? (
            <div className="flex flex-col items-center gap-1">
              {sessions.slice(0, 20).map((session) => {
                const isActive =
                  session.id === currentSessionId &&
                  location.pathname.startsWith("/chat");
                return (
                  <button
                    key={session.id}
                    onClick={() => onSelectSession(session.id)}
                    title={session.title}
                    className={`w-10 h-10 rounded-xl flex items-center justify-center transition-colors
                      ${
                        isActive
                          ? "bg-[#1e3a5f]/25 border border-[#1e3a5f]/40 text-[#2d9596]"
                          : "text-[#5a7080] hover:bg-[#162030] border border-transparent"
                      }`}
                  >
                    <MessageSquare size={16} />
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="space-y-4">
              {sessionGroups.map((group) => (
                <div key={group.label}>
                  <p className="text-xs font-medium text-[#3a4d5e] uppercase tracking-wide px-2 mb-1.5">
                    {group.label}
                  </p>
                  <div className="space-y-0.5">
                    {group.items.map((session) => (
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
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        {isCollapsed ? <CollapsedFooter /> : <SidebarFooter />}
      </aside>
    </>
  );
};
