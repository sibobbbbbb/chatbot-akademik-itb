import { type ReactNode } from "react";
import { type Table, type Row } from "@tanstack/react-table";
import { Loader2, FileText, ChevronLeft, ChevronRight } from "lucide-react";
import { APP_COLORS } from "@/utils/constants";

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
  entityLabel = "record",
  loadingText,
  errorText,
  emptyText,
  emptyFilterText,
  EmptyIcon,
}: GenericMobileCardListProps<T>) => {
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
            style={{ color: APP_COLORS.ITB_NAVY }}
          />
          <p className="text-sm text-gray-400">
            {loadingText ?? `Loading ${entityLabel}s...`}
          </p>
        </div>
      )}

      {/* Error */}
      {isError && (
        <div className="flex-1 flex items-center justify-center py-20">
          <p className="text-sm text-red-500">
            {errorText ?? `Failed to load ${entityLabel} data.`}
          </p>
        </div>
      )}

      {/* Empty */}
      {!isLoading && !isError && rows.length === 0 && (
        <div className="flex-1 flex flex-col items-center justify-center gap-2 py-20">
          {EmptyIcon ?? <FileText size={36} className="text-gray-200" />}
          <p className="text-sm text-gray-400 font-medium">
            {hasFilter
              ? (emptyFilterText ??
                `No ${entityLabel}s match your search or filter.`)
              : (emptyText ?? `No ${entityLabel}s found.`)}
          </p>
        </div>
      )}

      {/* Cards */}
      {!isLoading && !isError && rows.map((row) => renderCard(row))}

      {/* Pagination */}
      {!isLoading && !isError && (
        <div className="flex items-center justify-between pt-1 pb-1">
          <p className="text-xs text-gray-400">
            {totalRows} {entityLabel}
            {totalRows !== 1 ? "s" : ""}
          </p>
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-400">
              {table.getState().pagination.pageIndex + 1} /{" "}
              {table.getPageCount() || 1}
            </span>
            <div className="flex gap-1">
              <button
                onClick={() => table.previousPage()}
                disabled={!table.getCanPreviousPage()}
                className="p-1.5 rounded-lg border border-gray-200 bg-white text-gray-600 disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <ChevronLeft size={14} />
              </button>
              <button
                onClick={() => table.nextPage()}
                disabled={!table.getCanNextPage()}
                className="p-1.5 rounded-lg border border-gray-200 bg-white text-gray-600 disabled:opacity-40 disabled:cursor-not-allowed"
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
