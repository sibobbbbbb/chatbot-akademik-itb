import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";
import { CheckCircle, XCircle, AlertTriangle, Info } from "lucide-react";
import type { ReactNode } from "react";
import type { AuditLogStatus } from "../../types";

const STATUS_CONFIG: Record<
  AuditLogStatus,
  { labelKey: TranslationKey; color: string; icon: ReactNode }
> = {
  SUCCESS: {
    labelKey: "audit.status.success",
    color: "bg-emerald-50 dark:bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/30",
    icon: <CheckCircle size={14} />,
  },
  ERROR: {
    labelKey: "audit.status.error",
    color: "bg-red-50 dark:bg-red-500/15 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/30",
    icon: <XCircle size={14} />,
  },
  WARNING: {
    labelKey: "audit.status.warning",
    color: "bg-amber-50 dark:bg-amber-500/15 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-500/30",
    icon: <AlertTriangle size={14} />,
  },
  INFO: {
    labelKey: "audit.status.info",
    color: "bg-blue-50 dark:bg-blue-500/15 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-500/30",
    icon: <Info size={14} />,
  },
};

export const AuditStatusBadge = ({ status }: { status: AuditLogStatus }) => {
  const { t } = useI18n();
  const { labelKey, color, icon } = STATUS_CONFIG[status] ?? STATUS_CONFIG.INFO;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-1 rounded border text-[10px] font-semibold uppercase tracking-wider ${color}`}
    >
      {icon}
      {t(labelKey)}
    </span>
  );
};
