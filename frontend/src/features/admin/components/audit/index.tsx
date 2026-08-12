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
  { value: "all", label: "Semua" },
  { value: "SUCCESS", label: "Berhasil" },
  { value: "ERROR", label: "Error" },
  { value: "WARNING", label: "Peringatan" },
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

  // eslint-disable-next-line react-hooks/incompatible-library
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
        <h1 className="text-2xl font-bold text-foreground">
          Riwayat Aktivitas
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Pantau semua aktivitas admin, akses ke endpoint penting, dan error sistem.
        </p>
      </div>

      {/* Toolbar */}
      <TableToolbar
        globalFilter={globalFilter}
        onGlobalFilterChange={setGlobalFilter}
        searchPlaceholder="Cari berdasarkan pengguna, endpoint, atau detail..."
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
        loadingText="Memuat riwayat aktivitas..."
        errorText="Gagal memuat riwayat aktivitas."
        emptyText="Belum ada riwayat aktivitas."
        emptyFilterText="Tidak ada log yang cocok dengan pencarian."
        EmptyIcon={<Shield size={36} className="text-border-strong" />}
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
        loadingText="Memuat riwayat aktivitas..."
        errorText="Gagal memuat riwayat aktivitas. Silakan coba lagi."
        emptyText="Belum ada riwayat aktivitas."
        emptyFilterText="Tidak ada log yang cocok dengan pencarian."
        EmptyIcon={<Shield size={36} className="text-border-strong" />}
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
