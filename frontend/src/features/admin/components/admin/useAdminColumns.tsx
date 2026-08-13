import { useI18n } from "@/lib/i18n-context";
import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import { UserX, UserCheck } from "lucide-react";
import type { UserProfile } from "@/features/auth/types";
import { RoleBadge } from "./RoleBadge";
import { roleLabel } from "@/lib/roleLabel";

interface UseAdminColumnsProps {
  currentUserIdentity: string | undefined;
  onToggleRole: (
    identityNumber: string,
    currentIsAdmin: boolean,
    userName: string,
  ) => void;
  isMutating: boolean;
}

export const useAdminColumns = ({
  currentUserIdentity,
  onToggleRole,
  isMutating,
}: UseAdminColumnsProps): ColumnDef<UserProfile>[] =>
  {
  const { t } = useI18n();
  return useMemo(
    () => [
      {
        id: "user",
        accessorFn: (row) =>
          `${row.full_name} ${row.identity_number} ${row.email}`,
        header: t("user.col.user"),
        cell: ({ row }) => (
          <div className="flex items-center gap-3">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-primary-foreground font-bold text-xs shrink-0 ${
                row.original.is_admin ? "bg-neutral-800" : "bg-neutral-400"
              }`}
            >
              {row.original.full_name?.charAt(0) || "U"}
            </div>
            <div className="min-w-0">
              <p className="font-medium text-foreground truncate">
                {row.original.full_name}
              </p>
              <p className="text-xs text-muted-foreground truncate">
                {row.original.identity_number} • {row.original.email}
              </p>
            </div>
          </div>
        ),
        enableSorting: true,
      },
      {
        id: "role",
        accessorFn: (row) => row.role,
        header: t("user.col.role"),
        cell: ({ row }) => (
          <span className="text-sm text-muted-foreground">
            {roleLabel(row.original.role, t)}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "access_status",
        accessorFn: (row) =>
          row.is_super_admin ? "super_admin" : row.is_admin ? "admin" : "user",
        header: t("user.col.access"),
        cell: ({ row }) => (
          <RoleBadge
            isAdmin={row.original.is_admin}
            isSuperAdmin={row.original.is_super_admin}
          />
        ),
        enableSorting: true,
      },
      {
        id: "actions",
        header: () => (
          <span className="block text-right">{t("doc.col.action")}</span>
        ),
        enableSorting: false,
        cell: ({ row }) => {
          const user = row.original;
          const isSelf = currentUserIdentity === user.identity_number;
          if (isSelf || user.is_super_admin) {
            return (
              <div className="flex justify-end">
                <span className="text-xs text-muted-foreground italic">
                  {t("user.locked")}
                </span>
              </div>
            );
          }
          return (
            <div className="flex justify-end">
              <button
                onClick={() =>
                  onToggleRole(
                    user.identity_number,
                    user.is_admin,
                    user.full_name,
                  )
                }
                disabled={isMutating}
                className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors disabled:opacity-50 ${
                  user.is_admin
                    ? "bg-red-500/10 text-red-600 dark:text-red-400 hover:bg-red-500/20"
                    : "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/20"
                }`}
              >
                {user.is_admin ? (
                  <>
                    <UserX size={14} /> {t("user.regular")}
                  </>
                ) : (
                  <>
                    <UserCheck size={14} /> {t("user.makeAdmin")}
                  </>
                )}
              </button>
            </div>
          );
        },
      },
    ],
    [currentUserIdentity, onToggleRole, isMutating, t],
  );
};
