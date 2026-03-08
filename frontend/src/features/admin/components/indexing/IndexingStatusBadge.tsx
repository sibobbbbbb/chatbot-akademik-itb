import { CheckCircle2, XCircle, Clock, Cpu } from "lucide-react";
import type { ReactNode } from "react";
import type { JobStatus } from "../../types";

const STATUS_CONFIG: Record<string, { color: string; icon: ReactNode }> = {
  done: {
    color: "bg-emerald-100 text-emerald-700 border-emerald-200",
    icon: <CheckCircle2 size={15} />,
  },
  failed: {
    color: "bg-red-100 text-red-700 border-red-200",
    icon: <XCircle size={15} />,
  },
  pending: {
    color: "bg-gray-100 text-gray-700 border-gray-200",
    icon: <Clock size={15} />,
  },
};

// extracting / chunking / embedding / storing → animated "in progress"
const IN_PROGRESS_CONFIG = {
  color: "bg-blue-100 text-blue-700 border-blue-200",
  icon: <Cpu size={15} className="animate-pulse" />,
};

export const IndexingStatusBadge = ({ status }: { status: JobStatus }) => {
  const { color, icon } = STATUS_CONFIG[status] ?? IN_PROGRESS_CONFIG;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-xs font-semibold uppercase tracking-wider ${color}`}
    >
      {icon}
      {status}
    </span>
  );
};
