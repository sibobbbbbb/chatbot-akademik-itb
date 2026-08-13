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
import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type StatusFilter = "all" | AuditLogStatus;

const STATUS_FILTER_OPTIONS: { value: StatusFilter; labelKey: TranslationKey }[] = [
  { value: "all", labelKey: "common.all" as const },
  { value: "SUCCESS", labelKey: "audit.filter.success" as const },
  { value: "ERROR", labelKey: "audit.filter.error" as const },
  { value: "WARNING", labelKey: "audit.filter.warning" as const },
  { value: "INFO", labelKey: "audit.status.info" as const },
];

export const AuditLogView = () => {
  "use no memo";
  const [sorting, setSorting] = useState<SortingState>([
    { id: "timestamp", desc: true },
  ]);
  const { t } = useI18n();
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
        <h1 className="font-serif text-2xl text-foreground">
          {t("audit.title")}
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {t("audit.subtitle")}
        </p>
      </div>

      {/* Toolbar */}
      <TableToolbar
        globalFilter={globalFilter}
        onGlobalFilterChange={setGlobalFilter}
        searchPlaceholder={t("audit.search")}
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
        entityLabel={t("common.entity.log")}
        loadingText={t("audit.loading")}
        errorText={t("audit.loadFailed")}
        emptyText={t("audit.empty")}
        emptyFilterText={t("audit.noMatch")}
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
        entityLabel={t("common.entity.log")}
        loadingText={t("audit.loading")}
        errorText={t("audit.loadFailed")}
        emptyText={t("audit.empty")}
        emptyFilterText={t("audit.noMatch")}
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
