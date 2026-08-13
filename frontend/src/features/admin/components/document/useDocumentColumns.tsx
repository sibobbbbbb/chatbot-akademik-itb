import { useI18n } from "@/lib/i18n-context";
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
}: UseDocumentColumnsProps): ColumnDef<DocumentData>[] => {
  const { t } = useI18n();
  return useMemo<ColumnDef<DocumentData>[]>(
    () => [
      {
        id: "document",
        accessorFn: (row) => `${row.name} ${row.filename}`,
        header: t("doc.col.document"),
        cell: ({ row }) => (
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-500/10 text-blue-700 dark:text-blue-400 rounded-lg shrink-0">
              <FileText size={15} />
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-foreground truncate">
                {row.original.name}
              </p>
              <p className="text-xs text-muted-foreground truncate">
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
        header: t("doc.col.version"),
        cell: ({ row }) => (
          <span className="inline-flex px-2 py-1 rounded-md bg-subtle border border-border text-muted-foreground text-xs font-medium">
            {row.original.version}
          </span>
        ),
        enableSorting: true,
      },
      {
        id: "year",
        accessorFn: (row) => row.year ?? 0,
        header: t("doc.col.year"),
        cell: ({ row }) =>
          row.original.year ? (
            <span className="text-sm text-muted-foreground">{row.original.year}</span>
          ) : (
            <span className="text-border-strong text-sm">—</span>
          ),
        enableSorting: true,
      },
      {
        id: "category",
        accessorFn: (row) => row.category ?? "",
        header: t("doc.col.category"),
        cell: ({ row }) =>
          row.original.category ? (
            <span className="text-sm text-muted-foreground">
              {row.original.category}
            </span>
          ) : (
            <span className="text-border-strong text-sm">—</span>
          ),
        enableSorting: true,
      },
      {
        id: "status",
        accessorFn: (row) => row.status,
        header: t("doc.col.status"),
        cell: ({ row }) => <StatusBadge status={row.original.status} />,
        enableSorting: true,
      },
      {
        id: "actions",
        header: () => <span className="block text-right">{t("doc.col.action")}</span>,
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
    [deleteIsPending, deleteVariables, t],
  );
};

export { flexRender };
