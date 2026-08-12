import type { Row } from "@tanstack/react-table";
import type { AuditLog } from "../../types";
import { AuditStatusBadge } from "./AuditStatusBadge";
import { MethodBadge } from "./MethodBadge";

export const AuditLogMobileCard = ({ row }: { row: Row<AuditLog> }) => {
  const log = row.original;
  return (
    <div className="bg-background rounded-2xl border border-bubble p-4 flex flex-col gap-3">
      {/* User + status */}
      <div className="flex items-start justify-between gap-2">
        <span className="font-semibold text-foreground text-sm truncate">
          {log.user_identity}
        </span>
        <AuditStatusBadge status={log.status} />
      </div>

      {/* Method + endpoint */}
      <div className="flex items-center gap-2 flex-wrap">
        <MethodBadge method={log.action} />
        <span className="text-muted-foreground font-mono text-xs break-all">
          {log.endpoint.length > 45
            ? log.endpoint.substring(0, 45) + "..."
            : log.endpoint}
        </span>
      </div>

      {/* Details */}
      {log.details && (
        <p className="text-xs text-muted-foreground truncate" title={log.details}>
          {log.details}
        </p>
      )}

      {/* Timestamp */}
      <p className="text-xs text-muted-foreground">
        {new Date(log.timestamp).toLocaleString("id-ID", {
          year: "numeric",
          month: "short",
          day: "numeric",
          hour: "2-digit",
          minute: "2-digit",
        })}
      </p>
    </div>
  );
};
