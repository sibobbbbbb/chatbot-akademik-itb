import { Shield, ShieldAlert } from "lucide-react";

interface RoleBadgeProps {
  isAdmin: boolean;
  isSuperAdmin: boolean;
}

export const RoleBadge = ({ isAdmin, isSuperAdmin }: RoleBadgeProps) => {
  if (isSuperAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-purple-100 text-purple-700 text-xs font-semibold">
        <ShieldAlert size={14} /> Super Admin
      </span>
    );
  }
  if (isAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-100 text-blue-700 text-xs font-semibold">
        <Shield size={14} /> Admin
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-gray-100 text-gray-600 text-xs font-semibold">
      Regular User
    </span>
  );
};
