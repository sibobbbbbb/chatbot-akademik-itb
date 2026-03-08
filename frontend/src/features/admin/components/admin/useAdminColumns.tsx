import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import { UserX, UserCheck } from "lucide-react";
import type { UserProfile } from "@/features/auth/types";
import { RoleBadge } from "./RoleBadge";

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
  useMemo(
    () => [
      {
        id: "user",
        accessorFn: (row) =>
          `${row.full_name} ${row.identity_number} ${row.email}`,
        header: "User (NIM / Email)",
        cell: ({ row }) => (
          <div className="flex items-center gap-3">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-bold text-xs shrink-0 ${
                row.original.is_admin ? "bg-blue-600" : "bg-gray-400"
              }`}
            >
              {row.original.full_name?.charAt(0) || "U"}
            </div>
            <div className="min-w-0">
              <p className="font-medium text-gray-900 truncate">
                {row.original.full_name}
              </p>
              <p className="text-xs text-gray-500 truncate">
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
        header: "System Role",
        cell: ({ row }) => (
          <span className="text-sm text-gray-600 capitalize">
            {row.original.role?.toLowerCase() || "student"}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "access_status",
        accessorFn: (row) =>
          row.is_super_admin ? "super_admin" : row.is_admin ? "admin" : "user",
        header: "Access Status",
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
          <span className="block text-right">Action</span>
        ),
        enableSorting: false,
        cell: ({ row }) => {
          const user = row.original;
          const isSelf = currentUserIdentity === user.identity_number;
          if (isSelf || user.is_super_admin) {
            return (
              <div className="flex justify-end">
                <span className="text-xs text-gray-400 italic">
                  Cannot be modified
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
                    ? "bg-red-50 text-red-600 hover:bg-red-100"
                    : "bg-emerald-50 text-emerald-600 hover:bg-emerald-100"
                }`}
              >
                {user.is_admin ? (
                  <>
                    <UserX size={14} /> Demote to User
                  </>
                ) : (
                  <>
                    <UserCheck size={14} /> Promote to Admin
                  </>
                )}
              </button>
            </div>
          );
        },
      },
    ],
    [currentUserIdentity, onToggleRole, isMutating],
  );
