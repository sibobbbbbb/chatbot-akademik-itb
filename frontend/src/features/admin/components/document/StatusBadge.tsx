import { CheckCircle2, Loader2, Clock, XCircle, AlertCircle } from "lucide-react";
import type { DocumentStatus } from "../../types";

const STATUS_CONFIG: Record<
  DocumentStatus,
  { label: string; icon: React.ReactNode; className: string; pulse?: boolean }
> = {
  ACTIVE: {
    label: "Active",
    icon: <CheckCircle2 size={12} />,
    className: "bg-emerald-50 text-emerald-700",
  },
  INDEXING: {
    label: "Indexing",
    icon: <Loader2 size={12} className="animate-spin" />,
    className: "bg-blue-50 text-blue-600",
    pulse: true,
  },
  PENDING_SUPERSESSION: {
    label: "Pending",
    icon: <Clock size={12} />,
    className: "bg-amber-50 text-amber-600",
  },
  SUPERSEDED: {
    label: "Superseded",
    icon: <XCircle size={12} />,
    className: "bg-gray-100 text-gray-400",
  },
  FAILED: {
    label: "Failed",
    icon: <AlertCircle size={12} />,
    className: "bg-red-50 text-red-600",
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
