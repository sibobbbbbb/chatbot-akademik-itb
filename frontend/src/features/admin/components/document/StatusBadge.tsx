import { CheckCircle2, Loader2, Clock, XCircle, AlertCircle } from "lucide-react";
import type { DocumentStatus } from "../../types";

const STATUS_CONFIG: Record<
  DocumentStatus,
  { label: string; icon: React.ReactNode; className: string; pulse?: boolean }
> = {
  ACTIVE: {
    label: "Aktif",
    icon: <CheckCircle2 size={12} />,
    className: "bg-emerald-50 text-emerald-700 border border-emerald-200",
  },
  INDEXING: {
    label: "Diindeks",
    icon: <Loader2 size={12} className="animate-spin" />,
    className: "bg-blue-50 text-blue-700 border border-blue-200",
    pulse: true,
  },
  PENDING_SUPERSESSION: {
    label: "Pending Penggantian",
    icon: <Clock size={12} />,
    className: "bg-amber-50 text-amber-700 border border-amber-200",
  },
  SUPERSEDED: {
    label: "Digantikan",
    icon: <XCircle size={12} />,
    className: "bg-zinc-100 text-zinc-700 border border-zinc-300",
  },
  FAILED: {
    label: "Gagal",
    icon: <AlertCircle size={12} />,
    className: "bg-red-50 text-red-700 border border-red-200",
  },
};

export const StatusBadge = ({ status }: { status: DocumentStatus }) => {
  const config = STATUS_CONFIG[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold uppercase ${config.className} ${config.pulse ? "animate-pulse" : ""}`}
    >
      {config.icon}
      {config.label}
    </span>
  );
};
