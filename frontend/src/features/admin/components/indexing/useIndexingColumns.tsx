import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import type { IndexingJob } from "../../types";
import { IndexingStatusBadge } from "./IndexingStatusBadge";
import { IndexingProgressBar } from "./IndexingProgressBar";

export const useIndexingColumns = (): ColumnDef<IndexingJob>[] =>
  useMemo(
    () => [
      {
        id: "job_id",
        accessorFn: (row) => row.id,
        header: "Job ID",
        cell: ({ row }) => (
          <span className="font-medium text-gray-900">#{row.original.id}</span>
        ),
        enableSorting: true,
      },
      {
        id: "document",
        accessorFn: (row) => `${row.document_name} ${row.document_id}`,
        header: "Document",
        cell: ({ row }) => (
          <div>
            <p
              className="font-medium text-gray-900 truncate max-w-50"
              title={row.original.document_name}
            >
              {row.original.document_name || "Unknown Document"}
            </p>
            <p className="text-gray-400 text-[10px] mt-0.5 font-mono">
              ID: {row.original.document_id.split("-")[0]}
            </p>
          </div>
        ),
        enableSorting: true,
      },
      {
        id: "status",
        accessorFn: (row) => row.status,
        header: "Process Status",
        cell: ({ row }) => <IndexingStatusBadge status={row.original.status} />,
        enableSorting: true,
      },
      {
        id: "progress",
        accessorFn: (row) => row.progress_pct,
        header: "Progress",
        cell: ({ row }) => (
          <IndexingProgressBar
            status={row.original.status}
            progressPct={row.original.progress_pct}
            errorMsg={row.original.error_msg}
          />
        ),
        enableSorting: true,
      },
      {
        id: "created_at",
        accessorFn: (row) => row.created_at,
        header: "Start Time",
        cell: ({ row }) => (
          <span className="text-xs text-gray-500">
            {row.original.created_at
              ? new Date(row.original.created_at).toLocaleString("en-US")
              : "—"}
          </span>
        ),
        enableSorting: true,
      },
    ],
    [],
  );
