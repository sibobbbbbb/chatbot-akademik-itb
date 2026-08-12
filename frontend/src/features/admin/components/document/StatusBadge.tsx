import { CheckCircle2, Loader2, Clock, XCircle, AlertCircle } from "lucide-react";
import type { DocumentStatus } from "../../types";

const STATUS_CONFIG: Record<
  DocumentStatus,
  { label: string; icon: React.ReactNode; className: string; pulse?: boolean }
> = {
  ACTIVE: {
    label: "Aktif",
    icon: <CheckCircle2 size={12} />,
    className: "bg-emerald-50 dark:bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-500/30",
  },
  INDEXING: {
    label: "Diindeks",
    icon: <Loader2 size={12} className="animate-spin" />,
    className: "bg-blue-50 dark:bg-blue-500/15 text-blue-700 dark:text-blue-400 border border-blue-200 dark:border-blue-500/30",
    pulse: true,
  },
  PENDING_SUPERSESSION: {
    label: "Pending Penggantian",
    icon: <Clock size={12} />,
    className: "bg-amber-50 dark:bg-amber-500/15 text-amber-700 dark:text-amber-400 border border-amber-200 dark:border-amber-500/30",
  },
  SUPERSEDED: {
    label: "Digantikan",
    icon: <XCircle size={12} />,
    className: "bg-zinc-100 dark:bg-zinc-500/15 text-zinc-700 dark:text-zinc-400 border border-zinc-300 dark:border-zinc-500/30",
  },
  FAILED: {
    label: "Gagal",
    icon: <AlertCircle size={12} />,
    className: "bg-red-50 dark:bg-red-500/15 text-red-700 dark:text-red-400 border border-red-200 dark:border-red-500/30",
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
