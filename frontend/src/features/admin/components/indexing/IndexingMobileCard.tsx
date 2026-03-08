import type { Row } from "@tanstack/react-table";
import type { IndexingJob } from "../../types";
import { IndexingStatusBadge } from "./IndexingStatusBadge";
import { IndexingProgressBar } from "./IndexingProgressBar";

export const IndexingMobileCard = ({ row }: { row: Row<IndexingJob> }) => {
  const job = row.original;
  return (
    <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-4 flex flex-col gap-3">
      {/* Document name + status badge */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p
            className="font-semibold text-gray-900 text-sm truncate"
            title={job.document_name}
          >
            {job.document_name || "Unknown Document"}
          </p>
          <p className="text-xs text-gray-400 font-mono mt-0.5">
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

      {/* Timestamp */}
      <p className="text-xs text-gray-400">
        {job.created_at
          ? new Date(job.created_at).toLocaleString("en-US")
          : "—"}
      </p>
    </div>
  );
};
