import { CheckCircle2, XCircle, Clock, Cpu } from "lucide-react";
import type { ReactNode } from "react";
import type { JobStatus } from "../../types";

const STATUS_CONFIG: Record<string, { label: string; color: string; icon: ReactNode }> = {
  done: {
    label: "Selesai",
    color: "bg-emerald-50 text-emerald-700 border-emerald-200",
    icon: <CheckCircle2 size={15} />,
  },
  failed: {
    label: "Gagal",
    color: "bg-red-50 text-red-700 border-red-200",
    icon: <XCircle size={15} />,
  },
  pending: {
    label: "Pending",
    color: "bg-zinc-100 text-zinc-700 border-zinc-300",
    icon: <Clock size={15} />,
  },
};

const IN_PROGRESS_CONFIG = {
  color: "bg-blue-50 text-blue-700 border-blue-200",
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
