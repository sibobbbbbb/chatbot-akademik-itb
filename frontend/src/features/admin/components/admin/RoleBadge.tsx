import { Shield, ShieldAlert } from "lucide-react";

interface RoleBadgeProps {
  isAdmin: boolean;
  isSuperAdmin: boolean;
}

export const RoleBadge = ({ isAdmin, isSuperAdmin }: RoleBadgeProps) => {
  if (isSuperAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-purple-50 text-purple-700 border border-purple-200 text-xs font-semibold">
        <ShieldAlert size={14} /> Super Admin
      </span>
    );
  }
  if (isAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-50 text-blue-700 border border-blue-200 text-xs font-semibold">
        <Shield size={14} /> Admin
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-zinc-100 text-zinc-700 border border-zinc-300 text-xs font-semibold">
      Pengguna Biasa
    </span>
  );
};
