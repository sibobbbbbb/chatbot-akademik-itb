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
import { useI18n } from "@/lib/i18n-context";
import type { TranslationKey } from "@/lib/dictionary";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type JobFilter = "all" | "running" | "done" | "failed";

const JOB_FILTER_OPTIONS: { value: JobFilter; labelKey: TranslationKey }[] = [
  { value: "all", labelKey: "common.all" as const },
  { value: "running", labelKey: "index.filter.running" as const },
  { value: "done", labelKey: "index.filter.done" as const },
  { value: "failed", labelKey: "index.filter.failed" as const },
];

/** Spelled out, because "5d lalu" reads as five *days* rather than five detik. */
const formatAge = (
  seconds: number,
  t: (key: TranslationKey, vars?: Record<string, string | number>) => string,
) => {
  if (seconds < 5) return t("index.age.justNow");
  if (seconds < 60) return t("index.age.seconds", { count: seconds });
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return t("index.age.minutes", { count: minutes });
  return t("index.age.hours", { count: Math.floor(minutes / 60) });
};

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
  const { t } = useI18n();
  const [globalFilter, setGlobalFilter] = useState("");
  const [jobFilter, setJobFilter] = useState<JobFilter>("all");

  const {
    data: response,
    isLoading,
    isError,
    dataUpdatedAt,
  } = useIndexingJobs(0, 50);

  // Derive the age from the query's own fetch timestamp. Counting up from a
  // reset keyed on `response` never actually resets: React Query reuses the
  // same object reference when a refetch returns unchanged data, so the tick
  // ran forever and the number climbed without bound.
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const secondsAgo = dataUpdatedAt
    ? Math.max(0, Math.floor((now - dataUpdatedAt) / 1000))
    : 0;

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
          <h1 className="font-serif text-2xl text-foreground">{t("index.title")}</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {t("index.subtitle")}
          </p>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground shrink-0 mt-1">
          <RefreshCw size={12} className={isLoading ? "animate-spin" : ""} />
          <span>
            {isLoading ? t("index.refreshing") : t("index.updatedAgo", { age: formatAge(secondsAgo, t) })}
          </span>
        </div>
      </div>

      {/* Toolbar */}
      <TableToolbar
        globalFilter={globalFilter}
        onGlobalFilterChange={setGlobalFilter}
        searchPlaceholder={t("index.search")}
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
        entityLabel={t("common.entity.job")}
        loadingText={t("index.loading")}
        errorText={t("index.loadFailed")}
        emptyText={t("index.empty")}
        emptyFilterText={t("index.noMatch")}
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
        entityLabel={t("common.entity.job")}
        loadingText={t("index.loading")}
        errorText={t("index.loadFailed")}
        emptyText={t("index.empty")}
        emptyFilterText={t("index.noMatch")}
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
