import { useI18n } from "@/lib/i18n-context";
import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import type { AuditLog } from "../../types";
import { AuditStatusBadge } from "./AuditStatusBadge";
import { MethodBadge } from "./MethodBadge";

export const useAuditLogColumns = (): ColumnDef<AuditLog>[] =>
  {
  const { t } = useI18n();
  return useMemo(
    () => [
      {
        id: "timestamp",
        accessorFn: (row) => row.timestamp,
        header: t("audit.col.time"),
        cell: ({ row }) => (
          <span className="text-xs text-muted-foreground">
            {new Date(row.original.timestamp).toLocaleString("id-ID", {
              year: "numeric",
              month: "short",
              day: "numeric",
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            })}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "user",
        accessorFn: (row) => row.user_identity,
        header: t("audit.col.user"),
        cell: ({ row }) => (
          <span className="font-medium text-foreground text-sm">
            {row.original.user_identity}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "action",
        accessorFn: (row) => `${row.action} ${row.endpoint}`,
        header: t("audit.col.action"),
        cell: ({ row }) => (
          <div className="flex items-center gap-2">
            <MethodBadge method={row.original.action} />
            <span
              className="text-muted-foreground font-mono text-xs"
              title={row.original.endpoint}
            >
              {row.original.endpoint.length > 35
                ? row.original.endpoint.substring(0, 35) + "..."
                : row.original.endpoint}
            </span>
          </div>
        ),
        enableSorting: true,
      },
      {
        id: "status",
        accessorFn: (row) => row.status,
        header: t("audit.col.status"),
        cell: ({ row }) => <AuditStatusBadge status={row.original.status} />,
        enableSorting: true,
      },
      {
        id: "details",
        accessorFn: (row) => row.details ?? "",
        header: t("audit.col.detail"),
        cell: ({ row }) =>
          row.original.details ? (
            <p
              className="text-xs text-muted-foreground truncate max-w-xs"
              title={row.original.details}
            >
              {row.original.details}
            </p>
          ) : (
            <span className="text-xs text-border-strong">—</span>
          ),
        enableSorting: false,
      },
    ],
    [t],
  );
};
