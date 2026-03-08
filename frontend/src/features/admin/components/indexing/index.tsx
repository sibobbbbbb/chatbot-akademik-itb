import { useState, useMemo } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  type SortingState,
} from "@tanstack/react-table";
import { Database } from "lucide-react";
import { useIndexingJobs } from "../../api/useAdminQueries";
import { useIndexingColumns } from "./useIndexingColumns";
import { IndexingMobileCard } from "./IndexingMobileCard";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type JobFilter = "all" | "running" | "done" | "failed";

const JOB_FILTER_OPTIONS: { value: JobFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "running", label: "Running" },
  { value: "done", label: "Done" },
  { value: "failed", label: "Failed" },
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
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Indexing Monitor</h1>
        <p className="text-sm text-gray-500 mt-1">
          Monitor document chunking and embedding processes to Vector Database
          in real-time.
        </p>
      </div>

      {/* Toolbar */}
      <TableToolbar
        globalFilter={globalFilter}
        onGlobalFilterChange={setGlobalFilter}
        searchPlaceholder="Search by document name..."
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
        loadingText="Loading indexing jobs..."
        errorText="Failed to load indexing jobs."
        emptyText="No indexing history yet."
        emptyFilterText="No jobs match your search or filter."
        EmptyIcon={<Database size={36} className="text-gray-200" />}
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
        loadingText="Loading process data..."
        errorText="Failed to load indexing jobs. Please try again."
        emptyText="No indexing history yet."
        emptyFilterText="No jobs match your search or filter."
        EmptyIcon={<Database size={36} className="text-gray-200" />}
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
