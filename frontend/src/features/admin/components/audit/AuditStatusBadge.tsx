import { CheckCircle, XCircle, AlertTriangle, Info } from "lucide-react";
import type { ReactNode } from "react";
import type { AuditLogStatus } from "../../types";

const STATUS_CONFIG: Record<
  AuditLogStatus,
  { label: string; color: string; icon: ReactNode }
> = {
  SUCCESS: {
    label: "Sukses",
    color: "bg-emerald-50 text-emerald-700 border-emerald-200",
    icon: <CheckCircle size={14} />,
  },
  ERROR: {
    label: "Error",
    color: "bg-red-50 text-red-700 border-red-200",
    icon: <XCircle size={14} />,
  },
  WARNING: {
    label: "Peringatan",
    color: "bg-amber-50 text-amber-700 border-amber-200",
    icon: <AlertTriangle size={14} />,
  },
  INFO: {
    label: "Info",
    color: "bg-blue-50 text-blue-700 border-blue-200",
    icon: <Info size={14} />,
  },
};

export const AuditStatusBadge = ({ status }: { status: AuditLogStatus }) => {
  const { label, color, icon } = STATUS_CONFIG[status] ?? STATUS_CONFIG.INFO;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-1 rounded border text-[10px] font-semibold uppercase tracking-wider ${color}`}
    >
      {icon}
      {label}
    </span>
  );
};
