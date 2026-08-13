import { useI18n } from "@/lib/i18n-context";
import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import type { IndexingJob } from "../../types";
import { IndexingStatusBadge } from "./IndexingStatusBadge";
import { IndexingProgressBar } from "./IndexingProgressBar";

export const useIndexingColumns = (): ColumnDef<IndexingJob>[] =>
  {
  const { t } = useI18n();
  return useMemo(
    () => [
      {
        id: "job_id",
        accessorFn: (row) => row.id,
        header: t("index.col.job"),
        cell: ({ row }) => (
          <span className="font-medium text-foreground">#{row.original.id}</span>
        ),
        enableSorting: true,
      },
      {
        id: "document",
        accessorFn: (row) => `${row.document_name} ${row.document_id}`,
        header: t("index.col.document"),
        cell: ({ row }) => (
          <div>
            <p
              className="font-medium text-foreground truncate max-w-50"
              title={row.original.document_name}
            >
              {row.original.document_name || t("index.unknownDocument")}
            </p>
            <p className="text-muted-foreground text-[10px] mt-0.5 font-mono">
              ID: {row.original.document_id.split("-")[0]}
            </p>
          </div>
        ),
        enableSorting: true,
      },
      {
        id: "status",
        accessorFn: (row) => row.status,
        header: t("index.col.status"),
        cell: ({ row }) => <IndexingStatusBadge status={row.original.status} />,
        enableSorting: true,
      },
      {
        id: "progress",
        accessorFn: (row) => row.progress_pct,
        header: t("index.col.progress"),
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
        header: t("index.col.start"),
        cell: ({ row }) => (
          <span className="text-xs text-muted-foreground">
            {row.original.created_at
              ? new Date(row.original.created_at).toLocaleString("id-ID")
              : "—"}
          </span>
        ),
        enableSorting: true,
      },
    ],
    [t],
  );
};
