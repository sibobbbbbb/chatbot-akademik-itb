import { CheckCircle2, XCircle } from "lucide-react";

export const StatusBadge = ({ isActive }: { isActive: boolean }) =>
  isActive ? (
    <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-emerald-50 text-emerald-700 text-xs font-medium">
      <CheckCircle2 size={12} />
      Active
    </span>
  ) : (
    <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-gray-100 text-gray-400 text-xs font-medium">
      <XCircle size={12} />
      Replaced
    </span>
  );
