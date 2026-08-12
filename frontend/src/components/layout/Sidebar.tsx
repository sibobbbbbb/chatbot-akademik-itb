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
import { AdminMenuItem } from "./AdminMenuItem";
import { SessionItem } from "./SessionItem";
import { SidebarFooter } from "./SidebarFooter";
import { LogoutButton } from "./LogoutButton";
import { ThemeToggleIconButton } from "./ThemeToggle";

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
    className={`w-10 h-10 rounded-lg flex items-center justify-center transition-colors
      ${
        isActive
          ? "bg-bubble text-foreground"
          : "text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
      }`}
  >
    {icon}
  </Link>
);

const CollapsedFooter = () => {
  const { data: user } = useAuthUser();
  return (
    <div className="p-3 border-t border-border flex flex-col items-center gap-2 shrink-0">
      <div
        className="w-9 h-9 rounded-full flex items-center justify-center bg-bubble"
        title={user?.full_name}
      >
        <User size={16} className="text-foreground-secondary" />
      </div>
      <ThemeToggleIconButton />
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
                    bg-surface border-r border-border
                    transform transition-all duration-300 ease-in-out
                    ${isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}
                    ${isCollapsed ? "lg:w-16 w-72" : "w-72"}`}
      >
        {/* Header */}
        <div className="p-3 shrink-0">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              {!isCollapsed && (
                <h1 className="font-semibold text-[15px] text-foreground whitespace-nowrap leading-tight px-1">
                  Chatbot ITB
                </h1>
              )}
            </div>

            <div className="flex items-center gap-1 shrink-0">
              {/* Desktop collapse toggle */}
              {onToggleCollapse && (
                <button
                  onClick={onToggleCollapse}
                  className="hidden lg:flex p-1.5 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                  aria-label={isCollapsed ? "Perluas sidebar" : "Ciutkan sidebar"}
                  title={isCollapsed ? "Perluas sidebar" : "Ciutkan sidebar"}
                >
                  {isCollapsed ? (
                    <PanelLeftOpen size={17} className="text-muted-foreground" />
                  ) : (
                    <PanelLeftClose size={17} className="text-muted-foreground" />
                  )}
                </button>
              )}

              {/* Mobile close button */}
              <button
                onClick={onClose}
                className="lg:hidden p-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                aria-label="Tutup sidebar"
              >
                <X size={20} className="text-muted-foreground" />
              </button>
            </div>
          </div>
        </div>

        {/* New Chat */}
        <div className="px-2 pb-2 shrink-0">
          <button
            onClick={onNewChat}
            title={isCollapsed ? "Chat Baru" : undefined}
            className={`flex items-center gap-2.5 rounded-lg font-medium text-sm text-foreground
                       transition-colors hover:bg-black/5 dark:hover:bg-white/5 active:bg-black/8 dark:active:bg-white/8
                       ${isCollapsed ? "w-10 h-10 justify-center mx-auto" : "w-full px-2.5 py-2.5"}`}
          >
            <span
              className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 bg-black/6 dark:bg-white/10 text-foreground"
            >
              <Plus size={16} strokeWidth={2.5} />
            </span>
            {!isCollapsed && <span>Chat Baru</span>}
          </button>
        </div>

        {/* --- SCROLLABLE AREA --- */}
        <div className="flex-1 overflow-y-auto px-2 pb-3">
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
                  <div className="w-full border-t border-border my-1" />
                </div>
              ) : (
                <>
                  <button
                    onClick={() => setAdminPanelOpen((prev) => !prev)}
                    className="w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg
                               hover:bg-black/5 dark:hover:bg-white/5 transition-colors group"
                  >
                    <p className="text-xs font-medium text-faint-foreground uppercase tracking-wide">
                      Panel Admin
                    </p>
                    <ChevronDown
                      size={14}
                      className={`text-faint-foreground transition-transform duration-200 group-hover:text-muted-foreground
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
                border-t border-border pt-8
                ${isCollapsed ? "hidden lg:flex" : ""}`}
            >
              <MessageSquare size={28} className="text-border-strong mb-2" />
              {!isCollapsed && (
                <>
                  <p className="text-sm text-muted-foreground">Belum ada percakapan</p>
                  <p className="text-xs text-faint-foreground mt-1">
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
                    className={`w-10 h-10 rounded-lg flex items-center justify-center transition-colors
                      ${
                        isActive
                          ? "bg-bubble text-foreground"
                          : "text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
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
                  <p className="text-xs font-medium text-faint-foreground uppercase tracking-wide px-2.5 mb-1">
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
