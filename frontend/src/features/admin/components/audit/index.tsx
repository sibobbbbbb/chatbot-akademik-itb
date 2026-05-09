import { useState, useMemo } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  type SortingState,
} from "@tanstack/react-table";
import { Shield } from "lucide-react";
import { useAuditLogs } from "../../api/useAdminQueries";
import { type AuditLogStatus } from "../../types";
import { useAuditLogColumns } from "./useAuditLogColumns";
import { AuditLogMobileCard } from "./AuditLogMobileCard";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type StatusFilter = "all" | AuditLogStatus;

const STATUS_FILTER_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "SUCCESS", label: "Success" },
  { value: "ERROR", label: "Error" },
  { value: "WARNING", label: "Warning" },
  { value: "INFO", label: "Info" },
];

export const AuditLogView = () => {
  "use no memo";
  const [sorting, setSorting] = useState<SortingState>([
    { id: "timestamp", desc: true },
  ]);
  const [globalFilter, setGlobalFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");

  const { data: response, isLoading, isError } = useAuditLogs(0, 100);

  const tableData = useMemo(() => {
    const logs = response?.data ?? [];
    if (statusFilter !== "all")
      return logs.filter((l) => l.status === statusFilter);
    return logs;
  }, [response?.data, statusFilter]);

  const columns = useAuditLogColumns();

  const table = useReactTable({
    data: tableData,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 10 } },
  });

  const hasFilter = !!(globalFilter || statusFilter !== "all");

  return (
    <div className="p-6 flex flex-col h-full overflow-hidden">
      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">
          Audit Logs (Activity History)
        </h1>
        <p className="text-sm text-[#71717a] mt-1">
          Monitor all administrative actions, access to critical endpoints, and
          system errors.
        </p>
      </div>

      {/* Toolbar */}
      <TableToolbar
        globalFilter={globalFilter}
        onGlobalFilterChange={setGlobalFilter}
        searchPlaceholder="Search by user, endpoint, or details..."
        filterValue={statusFilter}
        onFilterChange={setStatusFilter}
        filterOptions={STATUS_FILTER_OPTIONS}
      />

      {/* Mobile Card List */}
      <GenericMobileCardList
        table={table}
        isLoading={isLoading}
        isError={isError}
        hasFilter={hasFilter}
        entityLabel="log"
        loadingText="Loading activity history..."
        errorText="Failed to load audit logs."
        emptyText="No activity history recorded yet."
        emptyFilterText="No logs match your search or filter."
        EmptyIcon={<Shield size={36} className="text-[#333333]" />}
        renderCard={(row) => (
          <AuditLogMobileCard key={row.original.id} row={row} />
        )}
      />

      {/* Desktop Table */}
      <GenericDesktopTable
        table={table}
        columnCount={columns.length}
        isLoading={isLoading}
        isError={isError}
        hasFilter={hasFilter}
        entityLabel="log"
        loadingText="Loading activity history..."
        errorText="Failed to load audit logs. Please try again."
        emptyText="No activity history recorded yet."
        emptyFilterText="No logs match your search or filter."
        EmptyIcon={<Shield size={36} className="text-[#333333]" />}
        colgroup={
          <colgroup>
            <col style={{ width: "16%" }} />
            <col style={{ width: "16%" }} />
            <col style={{ width: "30%" }} />
            <col style={{ width: "11%" }} />
            <col style={{ width: "27%" }} />
          </colgroup>
        }
      />
    </div>
  );
};
