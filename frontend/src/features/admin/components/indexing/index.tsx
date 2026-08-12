import { useState, useMemo, useEffect } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  type SortingState,
} from "@tanstack/react-table";
import { Database, RefreshCw } from "lucide-react";
import { useIndexingJobs } from "../../api/useAdminQueries";
import { useIndexingColumns } from "./useIndexingColumns";
import { IndexingMobileCard } from "./IndexingMobileCard";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type JobFilter = "all" | "running" | "done" | "failed";

const JOB_FILTER_OPTIONS: { value: JobFilter; label: string }[] = [
  { value: "all", label: "Semua" },
  { value: "running", label: "Sedang Diproses" },
  { value: "done", label: "Selesai" },
  { value: "failed", label: "Gagal" },
];

const RUNNING_STATUSES = new Set([
  "pending",
  "extracting",
  "chunking",
  "embedding",
  "storing",
]);

export const IndexingMonitorView = () => {
  "use no memo";
  const [sorting, setSorting] = useState<SortingState>([
    { id: "created_at", desc: true },
  ]);
  const [globalFilter, setGlobalFilter] = useState("");
  const [jobFilter, setJobFilter] = useState<JobFilter>("all");

  const { data: response, isLoading, isError } = useIndexingJobs(0, 50);
  const [secondsAgo, setSecondsAgo] = useState(0);

  useEffect(() => {
    setSecondsAgo(0);
  }, [response]);

  useEffect(() => {
    const t = setInterval(() => setSecondsAgo((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, []);

  const tableData = useMemo(() => {
    const jobs = response?.data ?? [];
    if (jobFilter === "running")
      return jobs.filter((j) => RUNNING_STATUSES.has(j.status));
    if (jobFilter === "done") return jobs.filter((j) => j.status === "done");
    if (jobFilter === "failed")
      return jobs.filter((j) => j.status === "failed");
    return jobs;
  }, [response?.data, jobFilter]);

  const columns = useIndexingColumns();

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

  const hasFilter = !!(globalFilter || jobFilter !== "all");

  return (
    <div className="p-6 flex flex-col h-full overflow-hidden">
      {/* Page Header */}
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Monitor Pengindeksan</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Pantau proses chunking dan embedding dokumen ke Vector Database secara real-time.
          </p>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground shrink-0 mt-1">
          <RefreshCw size={12} className={isLoading ? "animate-spin" : ""} />
          <span>
            {isLoading ? "Memperbarui..." : `Diperbarui ${secondsAgo}d lalu`}
          </span>
        </div>
      </div>

      {/* Toolbar */}
      <TableToolbar
        globalFilter={globalFilter}
        onGlobalFilterChange={setGlobalFilter}
        searchPlaceholder="Cari berdasarkan nama dokumen..."
        filterValue={jobFilter}
        onFilterChange={setJobFilter}
        filterOptions={JOB_FILTER_OPTIONS}
      />

      {/* Mobile Card List */}
      <GenericMobileCardList
        table={table}
        isLoading={isLoading}
        isError={isError}
        hasFilter={hasFilter}
        entityLabel="job"
        loadingText="Memuat data pengindeksan..."
        errorText="Gagal memuat data pengindeksan."
        emptyText="Belum ada riwayat pengindeksan."
        emptyFilterText="Tidak ada proses yang cocok dengan pencarian."
        EmptyIcon={<Database size={36} className="text-border-strong" />}
        renderCard={(row) => (
          <IndexingMobileCard key={row.original.id} row={row} />
        )}
      />

      {/* Desktop Table */}
      <GenericDesktopTable
        table={table}
        columnCount={columns.length}
        isLoading={isLoading}
        isError={isError}
        hasFilter={hasFilter}
        entityLabel="job"
        loadingText="Memuat data proses..."
        errorText="Gagal memuat data pengindeksan. Silakan coba lagi."
        emptyText="Belum ada riwayat pengindeksan."
        emptyFilterText="Tidak ada proses yang cocok dengan pencarian."
        EmptyIcon={<Database size={36} className="text-border-strong" />}
        colgroup={
          <colgroup>
            <col style={{ width: "8%" }} />
            <col style={{ width: "27%" }} />
            <col style={{ width: "16%" }} />
            <col style={{ width: "30%" }} />
            <col style={{ width: "19%" }} />
          </colgroup>
        }
      />
    </div>
  );
};
