import { type ReactNode } from "react";
import { useI18n } from "@/lib/i18n-context";
import { type Table, type Row } from "@tanstack/react-table";
import { Loader2, FileText, ChevronLeft, ChevronRight } from "lucide-react";

interface GenericMobileCardListProps<T> {
  table: Table<T>;
  isLoading: boolean;
  isError: boolean;
  hasFilter: boolean;
  renderCard: (row: Row<T>) => ReactNode;
  entityLabel?: string;
  loadingText?: string;
  errorText?: string;
  emptyText?: string;
  emptyFilterText?: string;
  EmptyIcon?: ReactNode;
}

export const GenericMobileCardList = <T,>({
  table,
  isLoading,
  isError,
  hasFilter,
  renderCard,
  entityLabel = "data",
  loadingText,
  errorText,
  emptyText,
  emptyFilterText,
  EmptyIcon,
}: GenericMobileCardListProps<T>) => {
  const { t } = useI18n();
  const rows = table.getRowModel().rows;
  const totalRows = table.getFilteredRowModel().rows.length;

  return (
    <div className="md:hidden flex-1 overflow-y-auto flex flex-col gap-3 pb-2">
      {/* Loading */}
      {isLoading && (
        <div className="flex-1 flex flex-col items-center justify-center gap-2 py-20">
          <Loader2
            className="animate-spin"
            size={22}
            style={{ color: "var(--color-primary)" }}
          />
          <p className="text-sm text-muted-foreground">
            {loadingText ?? t("common.loadingEntity", { entity: entityLabel })}
          </p>
        </div>
      )}

      {/* Error */}
      {isError && (
        <div className="flex-1 flex items-center justify-center py-20">
          <p className="text-sm text-red-400">
            {errorText ?? t("common.loadFailed", { entity: entityLabel })}
          </p>
        </div>
      )}

      {/* Empty */}
      {!isLoading && !isError && rows.length === 0 && (
        <div className="flex-1 flex flex-col items-center justify-center gap-2 py-20">
          {EmptyIcon ?? <FileText size={36} className="text-border-strong" />}
          <p className="text-sm text-muted-foreground font-medium">
            {hasFilter
              ? (emptyFilterText ??
                t("common.noMatch", { entity: entityLabel }))
              : (emptyText ?? t("common.emptyEntity", { entity: entityLabel }))}
          </p>
        </div>
      )}

      {/* Cards */}
      {!isLoading && !isError && rows.map((row) => renderCard(row))}

      {/* Pagination */}
      {!isLoading && !isError && (
        <div className="flex items-center justify-between pt-1 pb-1">
          <p className="text-xs text-muted-foreground">
            {t("common.count", { count: totalRows, entity: entityLabel })}
          </p>
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">
              {table.getState().pagination.pageIndex + 1} /{" "}
              {table.getPageCount() || 1}
            </span>
            <div className="flex gap-1">
              <button
                onClick={() => table.previousPage()}
                disabled={!table.getCanPreviousPage()}
                className="p-1.5 rounded-lg border border-border bg-background text-muted-foreground disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <ChevronLeft size={14} />
              </button>
              <button
                onClick={() => table.nextPage()}
                disabled={!table.getCanNextPage()}
                className="p-1.5 rounded-lg border border-border bg-background text-muted-foreground disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <ChevronRight size={14} />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
