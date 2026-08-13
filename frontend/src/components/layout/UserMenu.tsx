import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { User, LogOut, Sun, Moon, Languages } from "lucide-react";
import { useAuthUser, useLogout } from "@/features/auth/api/auth";
import { useTheme } from "@/lib/theme-context";
import { useI18n, LANGUAGE_LABELS, type Language } from "@/lib/i18n-context";
import { roleLabel } from "@/lib/roleLabel";
import { ConfirmDialog } from "@/components/ConfirmDialog";

const MENU_WIDTH = 240;

/**
 * Account menu in the sidebar footer. Theme and sign-out live behind the
 * profile row rather than sitting permanently in the rail, so the footer stays
 * quiet and the rail keeps its slots for navigation.
 */
export const UserMenu = ({ collapsed = false }: { collapsed?: boolean }) => {
  const { data: user } = useAuthUser();
  const { theme, toggleTheme } = useTheme();
  const { lang, setLang, t } = useI18n();
  const { mutate: logout, isPending } = useLogout();

  const [open, setOpen] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [anchor, setAnchor] = useState<{ left: number; bottom: number } | null>(
    null,
  );
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const isDark = theme === "dark";

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      const target = event.target as Node;
      if (
        triggerRef.current?.contains(target) ||
        menuRef.current?.contains(target)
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

  const toggleMenu = () => {
    const rect = triggerRef.current?.getBoundingClientRect();
    if (rect) {
      // Opens upward: the trigger sits at the foot of the sidebar.
      setAnchor({
        left: Math.max(8, Math.min(rect.left, window.innerWidth - MENU_WIDTH - 8)),
        bottom: window.innerHeight - rect.top + 8,
      });
    }
    setOpen((prev) => !prev);
  };

  const itemClass =
    "w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-sm text-foreground-secondary hover:bg-black/5 dark:hover:bg-white/5 hover:text-foreground transition-colors";

  return (
    <>
      <button
        ref={triggerRef}
        onClick={toggleMenu}
        aria-haspopup="menu"
        aria-expanded={open}
        title={collapsed ? user?.full_name : undefined}
        aria-label={collapsed ? t("account.menu") : undefined}
        className={
          collapsed
            ? "w-10 h-10 rounded-full flex items-center justify-center bg-bubble hover:opacity-80 transition-opacity"
            : "w-full flex items-center gap-2.5 p-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors text-left"
        }
      >
        <span
          className={`shrink-0 flex items-center justify-center rounded-full ${
            collapsed ? "" : "w-8 h-8 bg-bubble"
          }`}
        >
          <User size={16} className="text-foreground-secondary" />
        </span>
        {!collapsed && (
          <span className="flex-1 min-w-0">
            <span className="block text-sm font-medium text-foreground truncate">
              {user?.full_name || t("common.loading")}
            </span>
            <span className="block text-xs text-faint-foreground truncate">
              {roleLabel(user?.role, t)}
            </span>
          </span>
        )}
      </button>

      {open &&
        anchor &&
        createPortal(
          <div
            ref={menuRef}
            role="menu"
            className="fixed z-50 rounded-xl border border-border bg-surface shadow-xl p-1.5"
            style={{
              left: anchor.left,
              bottom: anchor.bottom,
              width: MENU_WIDTH,
            }}
          >
            <div className="px-2.5 py-2">
              <p className="text-sm font-medium text-foreground truncate">
                {user?.full_name || t("common.loading")}
              </p>
              <p className="text-xs text-faint-foreground truncate">
                {roleLabel(user?.role, t)}
              </p>
            </div>

            <div className="my-1 border-t border-border" />

            <div className="flex items-center gap-2.5 px-2.5 py-2 text-sm text-foreground-secondary">
              <Languages size={16} className="shrink-0" />
              <span className="flex-1 text-left">{t("account.language")}</span>
              <span className="flex rounded-md border border-border overflow-hidden shrink-0">
                {(Object.keys(LANGUAGE_LABELS) as Language[]).map((code) => (
                  <button
                    key={code}
                    onClick={() => setLang(code)}
                    aria-pressed={lang === code}
                    title={LANGUAGE_LABELS[code]}
                    className={`px-2 py-0.5 text-xs font-medium uppercase transition-colors ${
                      lang === code
                        ? "bg-itb text-white dark:text-[#10233f]"
                        : "text-muted-foreground hover:bg-black/5 dark:hover:bg-white/5"
                    }`}
                  >
                    {code}
                  </button>
                ))}
              </span>
            </div>

            <button role="menuitem" onClick={toggleTheme} className={itemClass}>
              {isDark ? <Moon size={16} /> : <Sun size={16} />}
              <span className="flex-1 text-left">
                {isDark ? t("account.darkMode") : t("account.lightMode")}
              </span>
              <span
                className={`relative w-9 h-5 rounded-full transition-colors shrink-0 ${
                  isDark ? "bg-itb" : "bg-border-strong"
                }`}
              >
                <span
                  className={`absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform ${
                    isDark ? "translate-x-4" : "translate-x-0"
                  }`}
                />
              </span>
            </button>

            <button
              role="menuitem"
              onClick={() => {
                setOpen(false);
                setConfirmOpen(true);
              }}
              disabled={isPending}
              className={`${itemClass} hover:text-red-600 dark:hover:text-red-400 disabled:opacity-50`}
            >
              <LogOut size={16} />
              {isPending ? t("account.signingOut") : t("account.signOut")}
            </button>
          </div>,
          document.body,
        )}

      <ConfirmDialog
        open={confirmOpen}
        // Signing out is routine and reversible — red is reserved for the
        // dialogs that actually destroy something.
        variant="info"
        icon={<LogOut size={18} />}
        title={t("account.signOutTitle")}
        description={t("account.signOutBody")}
        confirmLabel={t("account.signOut")}
        isPending={isPending}
        onConfirm={() => {
          logout();
          setConfirmOpen(false);
        }}
        onCancel={() => setConfirmOpen(false)}
      />
    </>
  );
};
