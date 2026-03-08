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
  const user = row.original;
  const isSelf = currentUserIdentity === user.identity_number;

  return (
    <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-4 flex flex-col gap-3">
      {/* Header: avatar + name + role badge */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div
            className={`w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm shrink-0 ${
              user.is_admin ? "bg-blue-600" : "bg-gray-400"
            }`}
          >
            {user.full_name?.charAt(0) || "U"}
          </div>
          <div className="min-w-0">
            <p className="font-semibold text-gray-900 truncate text-sm">
              {user.full_name}
            </p>
            <p className="text-xs text-gray-400 truncate">
              {user.identity_number} • {user.email}
            </p>
          </div>
        </div>
        <RoleBadge isAdmin={user.is_admin} isSuperAdmin={user.is_super_admin} />
      </div>

      {/* Footer: system role + action */}
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-500 capitalize bg-gray-50 border border-gray-200 px-2 py-1 rounded-md">
          {user.role?.toLowerCase() || "student"}
        </span>

        {isSelf || user.is_super_admin ? (
          <span className="text-xs text-gray-400 italic">Protected</span>
        ) : (
          <button
            onClick={() =>
              onToggleRole(user.identity_number, user.is_admin, user.full_name)
            }
            disabled={isMutating}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors disabled:opacity-50 ${
              user.is_admin
                ? "bg-red-50 text-red-600 hover:bg-red-100"
                : "bg-emerald-50 text-emerald-600 hover:bg-emerald-100"
            }`}
          >
            {user.is_admin ? (
              <>
                <UserX size={13} /> Demote
              </>
            ) : (
              <>
                <UserCheck size={13} /> Promote
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
};
