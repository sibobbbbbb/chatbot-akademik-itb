import { CheckCircle2, Loader2, Clock, XCircle, AlertCircle } from "lucide-react";
import type { DocumentStatus } from "../../types";

const STATUS_CONFIG: Record<
  DocumentStatus,
  { label: string; icon: React.ReactNode; className: string; pulse?: boolean }
> = {
  ACTIVE: {
    label: "Active",
    icon: <CheckCircle2 size={12} />,
    className: "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40",
  },
  INDEXING: {
    label: "Indexing",
    icon: <Loader2 size={12} className="animate-spin" />,
    className: "bg-blue-500/20 text-blue-300 border border-blue-500/40",
    pulse: true,
  },
  PENDING_SUPERSESSION: {
    label: "Pending",
    icon: <Clock size={12} />,
    className: "bg-amber-500/20 text-amber-300 border border-amber-500/40",
  },
  SUPERSEDED: {
    label: "Superseded",
    icon: <XCircle size={12} />,
    className: "bg-zinc-500/20 text-zinc-400 border border-zinc-500/40",
  },
  FAILED: {
    label: "Failed",
    icon: <AlertCircle size={12} />,
    className: "bg-red-500/20 text-red-300 border border-red-500/40",
  },
};

export const StatusBadge = ({ status }: { status: DocumentStatus }) => {
  const config = STATUS_CONFIG[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-xs font-medium ${config.className} ${config.pulse ? "animate-pulse" : ""}`}
    >
      {config.icon}
      {config.label}
    </span>
  );
};
