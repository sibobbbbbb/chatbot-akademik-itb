import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useLocation } from "react-router-dom";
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
  LayoutGrid,
} from "lucide-react";
import { useAuthUser } from "@/features/auth/api/auth";
import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";
import itbLogo from "@/assets/itb.svg";
import type { SidebarProps, ChatSession } from "@/features/chat/types";
import { AdminMenuItem } from "./AdminMenuItem";
import { SessionItem } from "./SessionItem";
import { SidebarFooter } from "./SidebarFooter";
import { UserMenu } from "./UserMenu";

const groupSessionsByDate = (sessions: ChatSession[]) => {
  const todayStart = new Date();
  todayStart.setHours(0, 0, 0, 0);
  const yesterdayStart = new Date(todayStart);
  yesterdayStart.setDate(yesterdayStart.getDate() - 1);
  const sevenDaysStart = new Date(todayStart);
  sevenDaysStart.setDate(sevenDaysStart.getDate() - 7);
  const thirtyDaysStart = new Date(todayStart);
  thirtyDaysStart.setDate(thirtyDaysStart.getDate() - 30);

  const groups: { label: TranslationKey; items: ChatSession[] }[] = [
    { label: "nav.group.today", items: [] },
    { label: "nav.group.yesterday", items: [] },
    { label: "nav.group.last7", items: [] },
    { label: "nav.group.last30", items: [] },
    { label: "nav.group.older", items: [] },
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

/**
 * Collapsed rail entry for the conversation list: one icon that opens the
 * sessions in a flyout, rather than spelling every session out down the rail.
 * The panel is portalled because the rail's scroll container would clip it.
 */
const CollapsedSessions = ({
  sessions,
  currentSessionId,
  onSelectSession,
  isChatRoute,
}: {
  sessions: ChatSession[];
  currentSessionId?: string;
  onSelectSession: (id: string) => void;
  isChatRoute: boolean;
}) => {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [anchor, setAnchor] = useState<{ top: number; left: number } | null>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      const target = event.target as Node;
      if (
        buttonRef.current?.contains(target) ||
        panelRef.current?.contains(target)
      ) {
        return;
      }
      setOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  const toggle = () => {
    const rect = buttonRef.current?.getBoundingClientRect();
    if (rect) setAnchor({ top: rect.top, left: rect.right + 8 });
    setOpen((prev) => !prev);
  };

  return (
    <>
      <button
        ref={buttonRef}
        onClick={toggle}
        title={t("nav.conversations")}
        aria-label={t("nav.conversations")}
        aria-expanded={open}
        className={`w-10 h-10 rounded-lg flex items-center justify-center transition-colors
          ${
            open || isChatRoute
              ? "bg-bubble text-foreground"
              : "text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
          }`}
      >
        <MessageSquare size={18} />
      </button>

      {open &&
        anchor &&
        createPortal(
          <div
            ref={panelRef}
            className="fixed z-50 w-64 overflow-y-auto rounded-xl border border-border
                       bg-surface shadow-xl p-2"
            style={{
              top: anchor.top,
              left: anchor.left,
              maxHeight: `calc(100dvh - ${anchor.top + 16}px)`,
            }}
          >
            <p className="px-2.5 py-1.5 text-[11px] font-medium uppercase tracking-[0.14em] text-faint-foreground">
              {t("nav.conversations")}
            </p>
            <div className="space-y-0.5">
              {sessions.map((session) => (
                <button
                  key={session.id}
                  onClick={() => {
                    onSelectSession(session.id);
                    setOpen(false);
                  }}
                  className={`w-full text-left truncate px-2.5 py-2 rounded-lg text-sm transition-colors
                    ${
                      session.id === currentSessionId && isChatRoute
                        ? "bg-bubble text-foreground"
                        : "text-foreground-secondary hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
                    }`}
                >
                  {session.title}
                </button>
              ))}
            </div>
          </div>,
          document.body,
        )}
    </>
  );
};

const CollapsedFooter = () => (
  <div className="p-3 border-t border-border flex flex-col items-center gap-2 shrink-0">
    <UserMenu collapsed />
  </div>
);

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
  const { t } = useI18n();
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
          <div
            className={`flex gap-2 ${
              isCollapsed
                ? "flex-col items-center"
                : "items-center justify-between"
            }`}
          >
            {isCollapsed && onToggleCollapse ? (
              /* On the rail the seal doubles as the expand control: it swaps to
                 the panel icon on hover, so the row needn't spend a second slot
                 on a separate toggle. */
              <button
                onClick={onToggleCollapse}
                aria-label={t("nav.expandSidebar")}
                title={t("nav.expandSidebar")}
                className="group relative w-10 h-10 rounded-lg flex items-center justify-center
                           hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
              >
                <img
                  src={itbLogo}
                  alt=""
                  className="w-7 h-7 object-contain transition-opacity
                             group-hover:opacity-0 group-focus-visible:opacity-0"
                />
                <PanelLeftOpen
                  size={18}
                  className="absolute text-muted-foreground opacity-0 transition-opacity
                             group-hover:opacity-100 group-focus-visible:opacity-100"
                />
              </button>
            ) : (
              <div className="flex items-center gap-2.5 px-1 min-w-0">
                <img
                  src={itbLogo}
                  alt=""
                  className="w-7 h-7 object-contain shrink-0"
                />
                {!isCollapsed && (
                  <h1 className="font-serif text-[15px] text-foreground whitespace-nowrap leading-tight">
                    {t("auth.product")}
                  </h1>
                )}
              </div>
            )}

            <div className="flex items-center gap-1 shrink-0">
              {/* Desktop collapse toggle — the rail folds this into the seal above. */}
              {onToggleCollapse && !isCollapsed && (
                <button
                  onClick={onToggleCollapse}
                  className="hidden lg:flex p-1.5 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                  aria-label={t("nav.collapseSidebar")}
                  title={t("nav.collapseSidebar")}
                >
                  <PanelLeftClose size={17} className="text-muted-foreground" />
                </button>
              )}

              {/* Mobile close button */}
              <button
                onClick={onClose}
                className="lg:hidden p-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors"
                aria-label={t("nav.closeSidebar")}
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
            title={isCollapsed ? t("nav.newChat") : undefined}
            className={`flex items-center gap-2.5 rounded-lg font-medium text-sm text-foreground
                       transition-colors hover:bg-black/5 dark:hover:bg-white/5 active:bg-black/8 dark:active:bg-white/8
                       ${isCollapsed ? "w-10 h-10 justify-center mx-auto" : "w-full px-2.5 py-2.5"}`}
          >
            <span
              className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 bg-black/6 dark:bg-white/10 text-foreground"
            >
              <Plus size={16} strokeWidth={2.5} />
            </span>
            {!isCollapsed && <span>{t("nav.newChat")}</span>}
          </button>
        </div>

        {/* --- SCROLLABLE AREA --- */}
        <div className="flex-1 overflow-y-auto px-2 pb-3">
          {/* ADMIN Menu */}
          {user?.is_admin && (
            <div className="mb-4">
              {isCollapsed ? (
                /* Collapsed rail shows the panel as one entry, mirroring the
                   expanded sidebar where the section starts folded shut.
                   Choosing it reopens the sidebar with the section unfolded. */
                <div className="flex flex-col items-center gap-1">
                  <button
                    onClick={() => {
                      setAdminPanelOpen(true);
                      onToggleCollapse?.();
                    }}
                    title={t("nav.adminPanel")}
                    aria-label={t("nav.adminPanel")}
                    className={`w-10 h-10 rounded-lg flex items-center justify-center transition-colors
                      ${
                        isOnAdminRoute
                          ? "bg-bubble text-foreground"
                          : "text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground"
                      }`}
                  >
                    <LayoutGrid size={18} />
                  </button>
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
                      {t("nav.adminPanel")}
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
                        label={t("nav.documents")}
                        isActive={location.pathname.startsWith(
                          "/admin/documents"
                        )}
                      />
                      <AdminMenuItem
                        to="/admin/indexing"
                        icon={<Database size={18} />}
                        label={t("nav.indexing")}
                        isActive={location.pathname.startsWith("/admin/indexing")}
                      />
                      <AdminMenuItem
                        to="/admin/audit-logs"
                        icon={<ShieldAlert size={18} />}
                        label={t("nav.audit")}
                        isActive={location.pathname.startsWith(
                          "/admin/audit-logs"
                        )}
                      />
                      {user?.is_super_admin && (
                        <AdminMenuItem
                          to="/super-admin"
                          icon={<UserRoundKey size={18} />}
                          label={t("nav.admins")}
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
                  <p className="text-sm text-muted-foreground">{t("nav.emptyTitle")}</p>
                  <p className="text-xs text-faint-foreground mt-1">
                    {t("nav.emptyHint")}
                  </p>
                </>
              )}
            </div>
          ) : isCollapsed ? (
            <div className="flex flex-col items-center gap-1">
              <CollapsedSessions
                sessions={sessions}
                currentSessionId={currentSessionId}
                onSelectSession={onSelectSession}
                isChatRoute={location.pathname.startsWith("/chat")}
              />
            </div>
          ) : (
            <div className="space-y-4">
              {sessionGroups.map((group) => (
                <div key={group.label}>
                  <p className="text-xs font-medium text-faint-foreground uppercase tracking-wide px-2.5 mb-1">
                    {t(group.label)}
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
