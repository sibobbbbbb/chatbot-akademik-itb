import { type ReactNode } from "react";
import { flexRender, type Table } from "@tanstack/react-table";
import { Loader2, FileText, ChevronLeft, ChevronRight } from "lucide-react";
import { APP_COLORS } from "@/utils/constants";
import { SortIcon } from "./SortIcon";

interface GenericDesktopTableProps<T> {
  table: Table<T>;
  columnCount: number;
  isLoading: boolean;
  isError: boolean;
  hasFilter: boolean;
  entityLabel?: string;
  loadingText?: string;
  errorText?: string;
  emptyText?: string;
  emptyFilterText?: string;
  emptyActionHint?: string;
  EmptyIcon?: ReactNode;
  colgroup?: ReactNode;
}

export const GenericDesktopTable = <T,>({
  table,
  columnCount,
  isLoading,
  isError,
  hasFilter,
  entityLabel = "record",
  loadingText,
  errorText,
  emptyText,
  emptyFilterText,
  emptyActionHint,
  EmptyIcon,
  colgroup,
}: GenericDesktopTableProps<T>) => {
  const totalRows = table.getFilteredRowModel().rows.length;

  return (
    <div className="hidden md:flex bg-[#111111] rounded-2xl border border-[#222222] flex-1 flex-col min-h-0 overflow-hidden">
      {/* Scrollable table area */}
      <div className="overflow-auto flex-1">
        <table className="w-full table-fixed text-left text-sm">
          {colgroup}

          {/* Header */}
          <thead className="bg-[#1a1a1a] border-b border-[#222222] sticky top-0 z-10">
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    className="py-3 px-4 text-xs font-semibold text-[#71717a] tracking-wide uppercase"
                  >
                    {header.column.getCanSort() ? (
                      <button
                        onClick={header.column.getToggleSortingHandler()}
                        className="flex items-center gap-1.5 hover:text-[#a1a1aa] transition-colors"
                      >
                        {flexRender(
                          header.column.columnDef.header,
                          header.getContext(),
                        )}
                        <SortIcon sorted={header.column.getIsSorted()} />
                      </button>
                    ) : (
                      flexRender(
                        header.column.columnDef.header,
                        header.getContext(),
                      )
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>

          {/* Body */}
          <tbody className="divide-y divide-[#222222]">
            {isLoading && (
              <tr>
                <td colSpan={columnCount} className="text-center">
                  <div className="flex flex-col items-center justify-center h-52 gap-2">
                    <Loader2
                      className="animate-spin mb-1"
                      size={22}
                      style={{ color: APP_COLORS.CYAN }}
                    />
                    <p className="text-sm text-[#71717a]">
                      {loadingText ?? `Loading ${entityLabel}s...`}
                    </p>
                  </div>
                </td>
              </tr>
            )}

            {isError && (
              <tr>
                <td colSpan={columnCount} className="text-center">
                  <div className="flex items-center justify-center h-52">
                    <p className="text-sm text-red-400">
                      {errorText ??
                        `Failed to load ${entityLabel} data. Please try again.`}
                    </p>
                  </div>
                </td>
              </tr>
            )}

            {!isLoading &&
              !isError &&
              table.getRowModel().rows.map((row) => (
                <tr
                  key={row.id}
                  className="hover:bg-[#1a1a1a]/60 transition-colors"
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="py-3 px-4">
                      {flexRender(
                        cell.column.columnDef.cell,
                        cell.getContext(),
                      )}
                    </td>
                  ))}
                </tr>
              ))}

            {!isLoading &&
              !isError &&
              table.getRowModel().rows.length === 0 && (
                <tr>
                  <td colSpan={columnCount} className="text-center">
                    <div className="flex flex-col items-center justify-center h-52 gap-2">
                      {EmptyIcon ?? (
                        <FileText size={36} className="text-[#333333]" />
                      )}
                      <p className="text-[#71717a] font-medium">
                        {hasFilter
                          ? (emptyFilterText ??
                            `No ${entityLabel}s match your search or filter.`)
                          : (emptyText ?? `No ${entityLabel}s found.`)}
                      </p>
                      {!hasFilter && emptyActionHint && (
                        <p className="text-[#444444] text-xs">
                          {emptyActionHint}
                        </p>
                      )}
                    </div>
                  </td>
                </tr>
              )}
          </tbody>
        </table>
      </div>

      {/* Pagination Footer */}
      <div className="flex items-center justify-between px-4 py-3 border-t border-[#222222] bg-[#1a1a1a] shrink-0">
        <p className="text-xs text-[#71717a]">
          {totalRows} {entityLabel}
          {totalRows !== 1 ? "s" : ""}
          {hasFilter ? " found" : " total"}
        </p>

        <div className="flex items-center gap-2">
          <select
            value={table.getState().pagination.pageSize}
            onChange={(e) => table.setPageSize(Number(e.target.value))}
            className="text-xs border border-[#333333] rounded-lg px-2 py-1.5 bg-[#111111] text-[#a1a1aa] outline-none cursor-pointer"
          >
            {[5, 10, 20, 50].map((size) => (
              <option key={size} value={size}>
                {size} / page
              </option>
            ))}
          </select>

          <span className="text-xs text-[#71717a] min-w-12 text-center">
            {table.getState().pagination.pageIndex + 1} /{" "}
            {table.getPageCount() || 1}
          </span>

          <div className="flex gap-1">
            <button
              onClick={() => table.previousPage()}
              disabled={!table.getCanPreviousPage()}
              className="p-1.5 rounded-lg border border-[#333333] bg-[#111111] text-[#a1a1aa] hover:bg-[#1a1a1a] disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft size={14} />
            </button>
            <button
              onClick={() => table.nextPage()}
              disabled={!table.getCanNextPage()}
              className="p-1.5 rounded-lg border border-[#333333] bg-[#111111] text-[#a1a1aa] hover:bg-[#1a1a1a] disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronRight size={14} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
