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
  useToggleDocument,
} from "../../api/useAdminQueries";
import { UploadDocumentModal } from "./UploadDocumentModal";
import { APP_COLORS } from "@/utils/constants";
import { useDocumentColumns } from "./useDocumentColumns";
import { DocumentActionButtons } from "./DocumentActionButtons";
import { AccessBadge } from "./AccessBadge";
import { StatusBadge } from "./StatusBadge";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";

type StatusFilter = "all" | "active" | "replaced";

const STATUS_FILTER_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "active", label: "Active" },
  { value: "replaced", label: "Replaced" },
];

const DOCUMENT_COLGROUP = (
  <colgroup>
    <col style={{ width: "35%" }} />
    <col style={{ width: "12%" }} />
    <col style={{ width: "16%" }} />
    <col style={{ width: "12%" }} />
    <col style={{ width: "13%" }} />
    <col style={{ width: "12%" }} />
  </colgroup>
);

type DeleteConfirmState = { id: string; name: string };

export const DocumentManagementView = () => {
  "use no memo";
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [deleteConfirm, setDeleteConfirm] = useState<DeleteConfirmState | null>(
    null,
  );

  const { data: response, isLoading, isError } = useDocuments(0, 100);
  const deleteMutation = useDeleteDocument();
  const toggleMutation = useToggleDocument();

  const tableData = useMemo(() => {
    const docs = response?.data ?? [];
    if (statusFilter === "active") return docs.filter((d) => d.is_active);
    if (statusFilter === "replaced") return docs.filter((d) => !d.is_active);
    return docs;
  }, [response?.data, statusFilter]);

  const handleDelete = (id: string, name: string) => {
    setDeleteConfirm({ id, name });
  };

  const handleConfirmDelete = () => {
    if (!deleteConfirm) return;
    deleteMutation.mutate(deleteConfirm.id);
    setDeleteConfirm(null);
  };

  const handleToggle = (id: string, activate: boolean) => {
    toggleMutation.mutate({ id, activate });
  };

  const columns = useDocumentColumns({
    onToggle: handleToggle,
    onDelete: handleDelete,
    toggleIsPending: toggleMutation.isPending,
    toggleVariables: toggleMutation.variables,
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
            <h1 className="text-2xl font-bold text-gray-900">
              RAG Document Management
            </h1>
            <p className="text-sm text-gray-500 mt-1">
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
          EmptyIcon={<FileText size={36} className="text-gray-200" />}
          renderCard={(row) => {
            const doc = row.original;
            return (
              <div
                key={doc.id}
                className="bg-white rounded-2xl border border-gray-200 shadow-sm p-4 flex flex-col gap-3"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="p-2 bg-blue-50 text-blue-600 rounded-lg shrink-0">
                      <FileText size={16} />
                    </div>
                    <div className="min-w-0">
                      <p className="font-semibold text-gray-900 truncate text-sm">
                        {doc.name}
                      </p>
                      <p className="text-xs text-gray-400 truncate">
                        {doc.filename}
                      </p>
                    </div>
                  </div>
                  <div className="shrink-0">
                    <DocumentActionButtons
                      doc={doc}
                      onToggle={handleToggle}
                      onDelete={handleDelete}
                      toggleIsPending={toggleMutation.isPending}
                      toggleVariables={toggleMutation.variables}
                      deleteIsPending={deleteMutation.isPending}
                      deleteVariables={deleteMutation.variables}
                    />
                  </div>
                </div>
                <div className="flex items-center flex-wrap gap-2">
                  <span className="inline-flex px-2 py-1 rounded-md bg-gray-100 text-gray-700 text-xs font-medium">
                    {doc.version}
                  </span>
                  {doc.year && (
                    <span className="text-xs text-gray-400">{doc.year}</span>
                  )}
                  {doc.category && (
                    <span className="text-xs text-gray-500 bg-gray-50 border border-gray-200 px-2 py-1 rounded-md">
                      {doc.category}
                    </span>
                  )}
                  <AccessBadge level={doc.access_level} />
                  <StatusBadge isActive={doc.is_active} />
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
          EmptyIcon={<FileText size={36} className="text-gray-200" />}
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
            <span className="font-medium text-gray-700">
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
