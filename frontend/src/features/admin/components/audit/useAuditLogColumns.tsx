import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import type { AuditLog } from "../../types";
import { AuditStatusBadge } from "./AuditStatusBadge";
import { MethodBadge } from "./MethodBadge";

export const useAuditLogColumns = (): ColumnDef<AuditLog>[] =>
  useMemo(
    () => [
      {
        id: "timestamp",
        accessorFn: (row) => row.timestamp,
        header: "Timestamp (UTC)",
        cell: ({ row }) => (
          <span className="text-xs text-[#71717a]">
            {new Date(row.original.timestamp).toLocaleString("en-US", {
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
        header: "User (NIM/Email)",
        cell: ({ row }) => (
          <span className="font-medium text-white text-sm">
            {row.original.user_identity}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "action",
        accessorFn: (row) => `${row.action} ${row.endpoint}`,
        header: "Action & Endpoint",
        cell: ({ row }) => (
          <div className="flex items-center gap-2">
            <MethodBadge method={row.original.action} />
            <span
              className="text-[#a1a1aa] font-mono text-xs"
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
        header: "Status",
        cell: ({ row }) => <AuditStatusBadge status={row.original.status} />,
        enableSorting: true,
      },
      {
        id: "details",
        accessorFn: (row) => row.details ?? "",
        header: "Details",
        cell: ({ row }) =>
          row.original.details ? (
            <p
              className="text-xs text-[#71717a] truncate max-w-xs"
              title={row.original.details}
            >
              {row.original.details}
            </p>
          ) : (
            <span className="text-xs text-[#444444]">—</span>
          ),
        enableSorting: false,
      },
    ],
    [],
  );
