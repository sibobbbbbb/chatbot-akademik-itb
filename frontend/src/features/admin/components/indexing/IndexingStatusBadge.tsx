import { CheckCircle2, XCircle, Clock, Cpu } from "lucide-react";
import type { ReactNode } from "react";
import type { JobStatus } from "../../types";

const STATUS_CONFIG: Record<string, { label: string; color: string; icon: ReactNode }> = {
  done: {
    label: "Selesai",
    color: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    icon: <CheckCircle2 size={15} />,
  },
  failed: {
    label: "Gagal",
    color: "bg-red-500/20 text-red-300 border-red-500/40",
    icon: <XCircle size={15} />,
  },
  pending: {
    label: "Pending",
    color: "bg-zinc-500/20 text-zinc-400 border-zinc-500/40",
    icon: <Clock size={15} />,
  },
};

const IN_PROGRESS_CONFIG = {
  color: "bg-blue-500/20 text-blue-300 border-blue-500/40",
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
