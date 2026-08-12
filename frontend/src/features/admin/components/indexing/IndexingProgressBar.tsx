import { APP_COLORS } from "@/utils/constants";
import type { JobStatus } from "../../types";

interface IndexingProgressBarProps {
  status: JobStatus;
  progressPct: number;
  errorMsg?: string | null;
}

export const IndexingProgressBar = ({
  status,
  progressPct,
  errorMsg,
}: IndexingProgressBarProps) => {
  const barColor =
    status === "failed"
      ? "#ef4444"
      : status === "done"
        ? "#10b981"
        : APP_COLORS.ITB_NAVY;

  return (
    <div>
      <div className="flex items-center gap-3">
        <div className="flex-1 h-2 bg-bubble rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-500 ease-out"
            style={{ width: `${progressPct}%`, backgroundColor: barColor }}
          />
        </div>
        <span className="text-xs font-medium text-faint-foreground w-10 shrink-0">
          {Math.round(progressPct)}%
        </span>
      </div>
      {errorMsg && (
        <p
          className="text-xs text-red-500 mt-1 truncate max-w-xs"
          title={errorMsg}
        >
          Error: {errorMsg}
        </p>
      )}
    </div>
  );
};
