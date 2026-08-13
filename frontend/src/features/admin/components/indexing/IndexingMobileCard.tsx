import { useI18n } from "@/lib/i18n-context";
import { useState, useEffect } from "react";
import type { Row } from "@tanstack/react-table";
import type { IndexingJob } from "../../types";
import { IndexingStatusBadge } from "./IndexingStatusBadge";
import { IndexingProgressBar } from "./IndexingProgressBar";

const RUNNING_STATUSES = new Set(["pending", "extracting", "chunking", "embedding", "storing"]);

const useElapsedTime = (startTime: string | null, active: boolean) => {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!active || !startTime) return;
    const start = new Date(startTime).getTime();
    const tick = () => setElapsed(Math.floor((Date.now() - start) / 1000));
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, [startTime, active]);
  return elapsed;
};

const formatElapsed = (s: number) => {
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m}m ${rem}s`;
};

export const IndexingMobileCard = ({ row }: { row: Row<IndexingJob> }) => {
  const { t } = useI18n();
  const job = row.original;
  const isRunning = RUNNING_STATUSES.has(job.status);
  const elapsed = useElapsedTime(job.created_at, isRunning);
  return (
    <div className="bg-background rounded-2xl border border-bubble p-4 flex flex-col gap-3">
      {/* Document name + status badge */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p
            className="font-semibold text-foreground text-sm truncate"
            title={job.document_name}
          >
            {job.document_name || t("index.unknownDocument")}
          </p>
          <p className="text-xs text-muted-foreground font-mono mt-0.5">
            Job #{job.id} • ID: {job.document_id.split("-")[0]}
          </p>
        </div>
        <IndexingStatusBadge status={job.status} />
      </div>

      {/* Progress bar */}
      <IndexingProgressBar
        status={job.status}
        progressPct={job.progress_pct}
        errorMsg={job.error_msg}
      />

      {/* Elapsed time (running) or timestamp */}
      <p className="text-xs text-muted-foreground">
        {isRunning ? (
          <span className="text-blue-700 dark:text-blue-400">Berjalan selama {formatElapsed(elapsed)}</span>
        ) : job.created_at ? (
          new Date(job.created_at).toLocaleString("id-ID")
        ) : "—"}
      </p>
    </div>
  );
};
