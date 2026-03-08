import { useMemo } from "react";
import { flexRender, type ColumnDef } from "@tanstack/react-table";
import { FileText } from "lucide-react";
import type { DocumentData } from "../../types";
import type { DocumentActionButtonsProps } from "./DocumentActionButtons";
import { DocumentActionButtons } from "./DocumentActionButtons";
import { StatusBadge } from "./StatusBadge";
import { AccessBadge } from "./AccessBadge";

type MutationProps = Omit<
  DocumentActionButtonsProps,
  "doc" | "onToggle" | "onDelete"
>;

interface UseDocumentColumnsProps extends MutationProps {
  onToggle: (id: string, activate: boolean) => void;
  onDelete: (id: string, name: string) => void;
}

export const useDocumentColumns = ({
  onToggle,
  onDelete,
  toggleIsPending,
  toggleVariables,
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
            <div className="p-2 bg-blue-50 text-blue-600 rounded-lg shrink-0">
              <FileText size={15} />
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-gray-900 truncate">
                {row.original.name}
              </p>
              <p className="text-xs text-gray-400 truncate">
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
          <div className="flex items-center gap-2">
            <span className="inline-flex px-2 py-1 rounded-md bg-gray-100 text-gray-700 text-xs font-medium">
              {row.original.version}
            </span>
            {row.original.year !== 0 ? (
              <span className="text-xs text-gray-400">{row.original.year}</span>
            ) : (
              <span className="text-gray-300 text-xs">-</span>
            )}
          </div>
        ),
        enableSorting: true,
      },
      {
        id: "category",
        accessorFn: (row) => row.category ?? "",
        header: "Category",
        cell: ({ row }) =>
          row.original.category ? (
            <span className="text-sm text-gray-600">
              {row.original.category}
            </span>
          ) : (
            <span className="text-gray-300 text-sm">—</span>
          ),
        enableSorting: true,
      },
      {
        id: "access_level",
        accessorFn: (row) => row.access_level,
        header: "Access",
        cell: ({ row }) => <AccessBadge level={row.original.access_level} />,
        enableSorting: true,
      },
      {
        id: "is_active",
        accessorFn: (row) => (row.is_active ? "active" : "replaced"),
        header: "Status",
        cell: ({ row }) => <StatusBadge isActive={row.original.is_active} />,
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
              onToggle={onToggle}
              onDelete={onDelete}
              toggleIsPending={toggleIsPending}
              toggleVariables={toggleVariables}
              deleteIsPending={deleteIsPending}
              deleteVariables={deleteVariables}
            />
          </div>
        ),
      },
    ],
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [toggleIsPending, toggleVariables, deleteIsPending, deleteVariables],
  );

export { flexRender };
