import { Shield, ShieldAlert } from "lucide-react";

interface RoleBadgeProps {
  isAdmin: boolean;
  isSuperAdmin: boolean;
}

export const RoleBadge = ({ isAdmin, isSuperAdmin }: RoleBadgeProps) => {
  if (isSuperAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-purple-500/20 text-purple-300 border border-purple-500/40 text-xs font-semibold">
        <ShieldAlert size={14} /> Super Admin
      </span>
    );
  }
  if (isAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-500/20 text-blue-300 border border-blue-500/40 text-xs font-semibold">
        <Shield size={14} /> Admin
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-zinc-500/20 text-zinc-400 border border-zinc-500/40 text-xs font-semibold">
      Pengguna Biasa
    </span>
  );
};
