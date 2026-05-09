import { useState, useMemo } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  type SortingState,
} from "@tanstack/react-table";
import { FileText, Plus, Trash2 } from "lucide-react";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import {
  useDocuments,
  useDeleteDocument,
} from "../../api/useAdminQueries";
import { UploadDocumentModal } from "./UploadDocumentModal";
import { APP_COLORS } from "@/utils/constants";
import { useDocumentColumns } from "./useDocumentColumns";
import { DocumentActionButtons } from "./DocumentActionButtons";
import { StatusBadge } from "./StatusBadge";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";
import type { DocumentStatus } from "../../types";

type StatusFilter = "all" | DocumentStatus;

const STATUS_FILTER_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "ACTIVE", label: "Active" },
  { value: "INDEXING", label: "Indexing" },
  { value: "PENDING_SUPERSESSION", label: "Pending" },
  { value: "SUPERSEDED", label: "Superseded" },
  { value: "FAILED", label: "Failed" },
];

const DOCUMENT_COLGROUP = (
  <colgroup>
    <col style={{ width: "34%" }} />
    <col style={{ width: "10%" }} />
    <col style={{ width: "8%" }} />
    <col style={{ width: "18%" }} />
    <col style={{ width: "14%" }} />
    <col style={{ width: "16%" }} />
  </colgroup>
);

type DeleteConfirmState = { id: string; name: string };

export const DocumentManagementView = () => {
  "use no memo";
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("ACTIVE");
  const [deleteConfirm, setDeleteConfirm] = useState<DeleteConfirmState | null>(
    null,
  );

  const { data: response, isLoading, isError } = useDocuments(0, 100);
  const deleteMutation = useDeleteDocument();

  const tableData = useMemo(() => {
    const docs = response?.data ?? [];
    if (statusFilter === "all") return docs;
    return docs.filter((d) => d.status === statusFilter);
  }, [response?.data, statusFilter]);

  const handleDelete = (id: string, name: string) => {
    setDeleteConfirm({ id, name });
  };

  const handleConfirmDelete = () => {
    if (!deleteConfirm) return;
    deleteMutation.mutate(deleteConfirm.id);
    setDeleteConfirm(null);
  };

  const columns = useDocumentColumns({
    onDelete: handleDelete,
    deleteIsPending: deleteMutation.isPending,
    deleteVariables: deleteMutation.variables,
  });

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

  const hasFilter = !!(globalFilter || statusFilter !== "all");

  return (
    <>
      <div className="p-6 flex flex-col h-full overflow-hidden">
        {/* Page Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white">
              RAG Document Management
            </h1>
            <p className="text-sm text-[#71717a] mt-1">
              Manage the knowledge base for ITB Chatbot.
            </p>
          </div>
          <button
            onClick={() => setIsModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white font-medium hover:shadow-md transition-all active:scale-[0.98] shrink-0"
            style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
          >
            <Plus size={17} />
            Upload Document
          </button>
        </div>

        {/* Toolbar */}
        <TableToolbar
          globalFilter={globalFilter}
          onGlobalFilterChange={setGlobalFilter}
          searchPlaceholder="Search by name or filename..."
          filterValue={statusFilter}
          onFilterChange={setStatusFilter}
          filterOptions={STATUS_FILTER_OPTIONS}
        />

        {/* Mobile Card List */}
        <GenericMobileCardList
          table={table}
          isLoading={isLoading}
          isError={isError}
          hasFilter={hasFilter}
          entityLabel="document"
          loadingText="Loading documents..."
          errorText="Failed to load document data."
          emptyText="No documents uploaded yet."
          emptyFilterText="No documents match your search or filter."
          EmptyIcon={<FileText size={36} className="text-[#333333]" />}
          renderCard={(row) => {
            const doc = row.original;
            return (
              <div
                key={doc.id}
                className="bg-[#111111] rounded-2xl border border-[#222222] p-4 flex flex-col gap-3"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="p-2 bg-[#1e3a5f]/20 text-[#06b6d4] rounded-lg shrink-0">
                      <FileText size={16} />
                    </div>
                    <div className="min-w-0">
                      <p className="font-semibold text-white truncate text-sm">
                        {doc.name}
                      </p>
                      <p className="text-xs text-[#71717a] truncate">
                        {doc.filename}
                      </p>
                    </div>
                  </div>
                  <div className="shrink-0">
                    <DocumentActionButtons
                      doc={doc}
                      onDelete={handleDelete}
                      deleteIsPending={deleteMutation.isPending}
                      deleteVariables={deleteMutation.variables}
                    />
                  </div>
                </div>
                <div className="flex items-center flex-wrap gap-2">
                  <span className="inline-flex px-2 py-1 rounded-md bg-[#1a1a1a] text-[#a1a1aa] text-xs font-medium border border-[#333333]">
                    {doc.version}
                  </span>
                  {doc.year && (
                    <span className="inline-flex px-2 py-1 rounded-md bg-[#1a1a1a] text-[#71717a] text-xs font-medium border border-[#333333]">
                      {doc.year}
                    </span>
                  )}
                  {doc.category && (
                    <span className="text-xs text-[#71717a] bg-[#1a1a1a] border border-[#333333] px-2 py-1 rounded-md">
                      {doc.category}
                    </span>
                  )}
                  <StatusBadge status={doc.status} />
                </div>
              </div>
            );
          }}
        />

        {/* Desktop Table */}
        <GenericDesktopTable
          table={table}
          columnCount={columns.length}
          isLoading={isLoading}
          isError={isError}
          hasFilter={hasFilter}
          entityLabel="document"
          loadingText="Loading documents..."
          errorText="Failed to load document data. Please try again."
          emptyText="No documents uploaded yet."
          emptyFilterText="No documents match your search or filter."
          emptyActionHint='Click "Upload Document" to add your first document.'
          EmptyIcon={<FileText size={36} className="text-[#333333]" />}
          colgroup={DOCUMENT_COLGROUP}
        />

        <UploadDocumentModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
        />
      </div>

      <ConfirmDialog
        open={!!deleteConfirm}
        variant="danger"
        icon={<Trash2 size={22} />}
        title="Delete Document"
        description={
          <>
            Permanently delete{" "}
            <span className="font-medium text-white">
              {deleteConfirm?.name}
            </span>
            ? This will remove it from the AI knowledge base and cannot be
            undone.
          </>
        }
        confirmLabel="Yes, Delete"
        isPending={deleteMutation.isPending}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteConfirm(null)}
      />
    </>
  );
};
