import { useI18n } from "@/lib/i18n-context";
import { Shield, ShieldAlert } from "lucide-react";

interface RoleBadgeProps {
  isAdmin: boolean;
  isSuperAdmin: boolean;
}

export const RoleBadge = ({ isAdmin, isSuperAdmin }: RoleBadgeProps) => {
  const { t } = useI18n();
  if (isSuperAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-purple-50 dark:bg-purple-500/15 text-purple-700 dark:text-purple-400 border border-purple-200 dark:border-purple-500/30 text-xs font-semibold">
        <ShieldAlert size={14} /> {t("user.superAdmin")}
      </span>
    );
  }
  if (isAdmin) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-50 dark:bg-blue-500/15 text-blue-700 dark:text-blue-400 border border-blue-200 dark:border-blue-500/30 text-xs font-semibold">
        <Shield size={14} /> {t("user.admin")}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-zinc-100 dark:bg-zinc-500/15 text-zinc-700 dark:text-zinc-400 border border-zinc-300 dark:border-zinc-500/30 text-xs font-semibold">
      {t("user.regular")}
    </span>
  );
};
