import { CheckCircle2, XCircle, Clock, Cpu } from "lucide-react";
import type { ReactNode } from "react";
import type { JobStatus } from "../../types";

const STATUS_CONFIG: Record<string, { label: string; color: string; icon: ReactNode }> = {
  done: {
    label: "Selesai",
    color: "bg-emerald-50 dark:bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/30",
    icon: <CheckCircle2 size={15} />,
  },
  failed: {
    label: "Gagal",
    color: "bg-red-50 dark:bg-red-500/15 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/30",
    icon: <XCircle size={15} />,
  },
  pending: {
    label: "Pending",
    color: "bg-zinc-100 dark:bg-zinc-500/15 text-zinc-700 dark:text-zinc-400 border-zinc-300 dark:border-zinc-500/30",
    icon: <Clock size={15} />,
  },
};

const IN_PROGRESS_CONFIG = {
  color: "bg-blue-50 dark:bg-blue-500/15 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-500/30",
  icon: <Cpu size={15} className="animate-pulse" />,
};

export const IndexingStatusBadge = ({ status }: { status: JobStatus }) => {
  const { label, color, icon } = STATUS_CONFIG[status] ?? IN_PROGRESS_CONFIG;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-xs font-semibold uppercase tracking-wider ${color}`}
    >
      {icon}
      {label}
    </span>
  );
};
