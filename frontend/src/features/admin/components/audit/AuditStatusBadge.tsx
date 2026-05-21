import { CheckCircle, XCircle, AlertTriangle, Info } from "lucide-react";
import type { ReactNode } from "react";
import type { AuditLogStatus } from "../../types";

const STATUS_CONFIG: Record<
  AuditLogStatus,
  { label: string; color: string; icon: ReactNode }
> = {
  SUCCESS: {
    label: "Sukses",
    color: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    icon: <CheckCircle size={14} />,
  },
  ERROR: {
    label: "Error",
    color: "bg-red-500/20 text-red-300 border-red-500/40",
    icon: <XCircle size={14} />,
  },
  WARNING: {
    label: "Peringatan",
    color: "bg-amber-500/20 text-amber-300 border-amber-500/40",
    icon: <AlertTriangle size={14} />,
  },
  INFO: {
    label: "Info",
    color: "bg-blue-500/20 text-blue-300 border-blue-500/40",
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
