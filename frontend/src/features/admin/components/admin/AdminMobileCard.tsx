import { useI18n } from "@/lib/i18n-context";
import { roleLabel } from "@/lib/roleLabel";
import { UserX, UserCheck } from "lucide-react";
import { type Row } from "@tanstack/react-table";
import type { UserProfile } from "@/features/auth/types";
import { RoleBadge } from "./RoleBadge";

interface AdminMobileCardProps {
  row: Row<UserProfile>;
  currentUserIdentity: string | undefined;
  onToggleRole: (
    identityNumber: string,
    currentIsAdmin: boolean,
    userName: string,
  ) => void;
  isMutating: boolean;
}

export const AdminMobileCard = ({
  row,
  currentUserIdentity,
  onToggleRole,
  isMutating,
}: AdminMobileCardProps) => {
  const { t } = useI18n();
  const user = row.original;
  const isSelf = currentUserIdentity === user.identity_number;

  return (
    <div className="bg-background rounded-2xl border border-bubble p-4 flex flex-col gap-3">
      {/* Header: avatar + name + role badge */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div
            className={`w-9 h-9 rounded-full flex items-center justify-center text-primary-foreground font-bold text-sm shrink-0 ${
              user.is_admin ? "bg-neutral-800" : "bg-neutral-400"
            }`}
          >
            {user.full_name?.charAt(0) || "U"}
          </div>
          <div className="min-w-0">
            <p className="font-semibold text-foreground truncate text-sm">
              {user.full_name}
            </p>
            <p className="text-xs text-muted-foreground truncate">
              {user.identity_number} • {user.email}
            </p>
          </div>
        </div>
        <RoleBadge isAdmin={user.is_admin} isSuperAdmin={user.is_super_admin} />
      </div>

      {/* Footer: system role + action */}
      <div className="flex items-center justify-between">
        <span className="text-xs text-muted-foreground capitalize bg-subtle border border-border px-2 py-1 rounded-md">
          {roleLabel(user.role, t)}
        </span>

        {isSelf || user.is_super_admin ? (
          <span className="text-xs text-muted-foreground italic">{t("user.locked")}</span>
        ) : (
          <button
            onClick={() =>
              onToggleRole(user.identity_number, user.is_admin, user.full_name)
            }
            disabled={isMutating}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors disabled:opacity-50 ${
              user.is_admin
                ? "bg-red-500/10 text-red-600 dark:text-red-400 hover:bg-red-500/20"
                : "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/20"
            }`}
          >
            {user.is_admin ? (
              <>
                <UserX size={13} /> {t("user.demote")}
              </>
            ) : (
              <>
                <UserCheck size={13} /> {t("user.makeAdmin")}
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
};
