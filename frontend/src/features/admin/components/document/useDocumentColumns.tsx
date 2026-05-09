import { useMemo } from "react";
import { flexRender, type ColumnDef } from "@tanstack/react-table";
import { FileText } from "lucide-react";
import type { DocumentData } from "../../types";
import type { DocumentActionButtonsProps } from "./DocumentActionButtons";
import { DocumentActionButtons } from "./DocumentActionButtons";
import { StatusBadge } from "./StatusBadge";

type MutationProps = Omit<DocumentActionButtonsProps, "doc" | "onDelete">;

interface UseDocumentColumnsProps extends MutationProps {
  onDelete: (id: string, name: string) => void;
}

export const useDocumentColumns = ({
  onDelete,
  deleteIsPending,
  deleteVariables,
}: UseDocumentColumnsProps): ColumnDef<DocumentData>[] =>
  useMemo<ColumnDef<DocumentData>[]>(
    () => [
      {
        id: "document",
        accessorFn: (row) => `${row.name} ${row.filename}`,
        header: "Document",
        cell: ({ row }) => (
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-500/20 text-blue-300 rounded-lg shrink-0">
              <FileText size={15} />
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-white truncate">
                {row.original.name}
              </p>
              <p className="text-xs text-[#71717a] truncate">
                {row.original.filename}
              </p>
            </div>
          </div>
        ),
        enableSorting: true,
      },
      {
        id: "version",
        accessorFn: (row) => row.version,
        header: "Version",
        cell: ({ row }) => (
          <span className="inline-flex px-2 py-1 rounded-md bg-[#1a1a1a] border border-[#333333] text-[#a1a1aa] text-xs font-medium">
            {row.original.version}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "year",
        accessorFn: (row) => row.year ?? 0,
        header: "Year",
        cell: ({ row }) =>
          row.original.year ? (
            <span className="text-sm text-[#a1a1aa]">{row.original.year}</span>
          ) : (
            <span className="text-[#444444] text-sm">—</span>
          ),
        enableSorting: true,
      },
      {
        id: "category",
        accessorFn: (row) => row.category ?? "",
        header: "Category",
        cell: ({ row }) =>
          row.original.category ? (
            <span className="text-sm text-[#a1a1aa]">
              {row.original.category}
            </span>
          ) : (
            <span className="text-[#444444] text-sm">—</span>
          ),
        enableSorting: true,
      },
      {
        id: "status",
        accessorFn: (row) => row.status,
        header: "Status",
        cell: ({ row }) => <StatusBadge status={row.original.status} />,
        enableSorting: true,
      },
      {
        id: "actions",
        header: () => <span className="block text-right">Actions</span>,
        enableSorting: false,
        cell: ({ row }) => (
          <div className="flex justify-end">
            <DocumentActionButtons
              doc={row.original}
              onDelete={onDelete}
              deleteIsPending={deleteIsPending}
              deleteVariables={deleteVariables}
            />
          </div>
        ),
      },
    ],
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [deleteIsPending, deleteVariables],
  );

export { flexRender };
