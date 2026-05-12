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
  onEdit: (doc: DocumentData) => void;
}

export const useDocumentColumns = ({
  onDelete,
  onEdit,
  deleteIsPending,
  deleteVariables,
}: UseDocumentColumnsProps): ColumnDef<DocumentData>[] =>
  useMemo<ColumnDef<DocumentData>[]>(
    () => [
      {
        id: "document",
        accessorFn: (row) => `${row.name} ${row.filename}`,
        header: "Dokumen",
        cell: ({ row }) => (
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-500/20 text-blue-300 rounded-lg shrink-0">
              <FileText size={15} />
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-white truncate">
                {row.original.name}
              </p>
              <p className="text-xs text-[#5a7080] truncate">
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
        header: "Versi",
        cell: ({ row }) => (
          <span className="inline-flex px-2 py-1 rounded-md bg-[#162030] border border-[#1e2d3d] text-[#8a9bb0] text-xs font-medium">
            {row.original.version}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "year",
        accessorFn: (row) => row.year ?? 0,
        header: "Tahun",
        cell: ({ row }) =>
          row.original.year ? (
            <span className="text-sm text-[#8a9bb0]">{row.original.year}</span>
          ) : (
            <span className="text-[#3a4d5e] text-sm">—</span>
          ),
        enableSorting: true,
      },
      {
        id: "category",
        accessorFn: (row) => row.category ?? "",
        header: "Kategori",
        cell: ({ row }) =>
          row.original.category ? (
            <span className="text-sm text-[#8a9bb0]">
              {row.original.category}
            </span>
          ) : (
            <span className="text-[#3a4d5e] text-sm">—</span>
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
        header: () => <span className="block text-right">Aksi</span>,
        enableSorting: false,
        cell: ({ row }) => (
          <div className="flex justify-end">
            <DocumentActionButtons
              doc={row.original}
              onDelete={onDelete}
              onEdit={onEdit}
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
