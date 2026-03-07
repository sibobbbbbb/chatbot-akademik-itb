import { Shield, ShieldAlert, UserX, UserCheck, Loader2 } from "lucide-react";
import { useUsers, useUpdateUserRole } from "../api/useAdminQueries";
import { useAuthUser } from "@/features/auth/api/auth";
import type { UserProfile } from "@/features/auth/types";

export const AdminManagementView = () => {
  const { data: currentUser } = useAuthUser();
  const { data: response, isLoading } = useUsers(0, 100);
  const roleMutation = useUpdateUserRole();

  const handleToggleRole = (
    identityNumber: string,
    currentIsAdmin: boolean,
    userName: string,
  ) => {
    const actionText = currentIsAdmin ? "REVOKE" : "GRANT";
    const actionType = currentIsAdmin ? "demote" : "promote";

    if (
      window.confirm(
        `Are you sure you want to ${actionText} Admin access for ${userName}?`,
      )
    ) {
      roleMutation.mutate({ identityNumber, action: actionType });
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto flex flex-col h-full overflow-hidden">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
          <ShieldAlert className="text-red-600" />
          Super Admin Access Management
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Manage user permissions. Promote students to Admin, or demote Admins
          back to regular users.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm flex-1 overflow-hidden flex flex-col">
        <div className="overflow-x-auto flex-1">
          <table className="w-full text-left text-sm whitespace-nowrap">
            <thead className="bg-gray-50 text-gray-600 font-medium sticky top-0 border-b border-gray-200">
              <tr>
                <th className="py-3 px-4">User (NIM / Email)</th>
                <th className="py-3 px-4">System Role</th>
                <th className="py-3 px-4">Access Status</th>
                <th className="py-3 px-4 text-right">Super Admin Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {isLoading && (
                <tr>
                  <td colSpan={4} className="py-12 text-center">
                    <Loader2 className="animate-spin h-8 w-8 text-red-600 mx-auto" />
                    <p className="text-gray-500 mt-2">Loading user data...</p>
                  </td>
                </tr>
              )}

              {response?.data.map((user: UserProfile) => (
                <tr
                  key={user.id}
                  className="hover:bg-gray-50/50 transition-colors"
                >
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-3">
                      <div
                        className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-bold text-xs ${user.is_admin ? "bg-blue-600" : "bg-gray-400"}`}
                      >
                        {user.full_name?.charAt(0) || "U"}
                      </div>
                      <div>
                        <p className="font-medium text-gray-900">
                          {user.full_name}
                        </p>
                        <p className="text-xs text-gray-500">
                          {user.identity_number} • {user.email}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-gray-600 capitalize">
                    {user.role?.toLowerCase() || "Student"}
                  </td>
                  <td className="py-3 px-4">
                    {user.is_super_admin ? (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-purple-100 text-purple-700 text-xs font-semibold">
                        <ShieldAlert size={14} /> Super Admin
                      </span>
                    ) : user.is_admin ? (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-100 text-blue-700 text-xs font-semibold">
                        <Shield size={14} /> Admin
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-gray-100 text-gray-600 text-xs font-semibold">
                        Regular User
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-right">
                    {currentUser?.identity_number === user.identity_number ||
                    user.is_super_admin ? (
                      <span className="text-xs text-gray-400 italic">
                        Cannot be modified
                      </span>
                    ) : (
                      <button
                        onClick={() =>
                          handleToggleRole(
                            user.identity_number,
                            user.is_admin,
                            user.full_name,
                          )
                        }
                        disabled={roleMutation.isPending}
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
                    )}
                  </td>
                </tr>
              ))}

              {response?.data.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={4} className="py-12 text-center text-gray-500">
                    No registered users found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
