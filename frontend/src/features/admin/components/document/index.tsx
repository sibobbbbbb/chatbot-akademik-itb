import { useState, useMemo, useEffect } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  type SortingState,
} from "@tanstack/react-table";
import { useQueryClient } from "@tanstack/react-query";
import { FileText, Plus, Trash2, CheckCircle2, X, AlertCircle } from "lucide-react";
import { useI18n } from "@/lib/i18n-context";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import {
  useDocuments,
  useDeleteDocument,
  useIndexingJobs,
  adminKeys,
} from "../../api/useAdminQueries";
import { UploadDocumentModal } from "./UploadDocumentModal";
import { EditDocumentModal } from "./EditDocumentModal";
import { useDocumentColumns } from "./useDocumentColumns";
import { DocumentActionButtons } from "./DocumentActionButtons";
import { StatusBadge } from "./StatusBadge";
import { TableToolbar } from "../shared/TableToolbar";
import { GenericDesktopTable } from "../shared/GenericDesktopTable";
import { GenericMobileCardList } from "../shared/GenericMobileCardList";
import type { DocumentStatus, DocumentData } from "../../types";

import type { TranslationKey } from "@/lib/dictionary";

type StatusFilter = "all" | DocumentStatus;

const STATUS_FILTER_OPTIONS: { value: StatusFilter; labelKey: TranslationKey }[] = [
  { value: "all", labelKey: "common.all" as const },
  { value: "ACTIVE", labelKey: "doc.status.active" as const },
  { value: "INDEXING", labelKey: "doc.status.indexing" as const },
  { value: "PENDING_SUPERSESSION", labelKey: "doc.status.pendingSupersession" as const },
  { value: "SUPERSEDED", labelKey: "doc.status.superseded" as const },
  { value: "FAILED", labelKey: "doc.status.failed" as const },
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

const STATUS_LEFT_BORDER: Record<string, string> = {
  ACTIVE: "border-l-4 border-l-emerald-500/60",
  INDEXING: "border-l-4 border-l-blue-500/60",
  PENDING_SUPERSESSION: "border-l-4 border-l-amber-500/60",
  SUPERSEDED: "border-l-4 border-l-zinc-500/40",
  FAILED: "border-l-4 border-l-red-500/60",
};

export const DocumentManagementView = () => {
  "use no memo";
  const { t } = useI18n();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [successBanner, setSuccessBanner] = useState<string | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [deleteConfirm, setDeleteConfirm] = useState<DeleteConfirmState | null>(
    null,
  );

  const { data: response, isLoading, isError } = useDocuments(0, 100);
  const deleteMutation = useDeleteDocument();
  
  // Polling indexing jobs to auto-refresh document status
  const queryClient = useQueryClient();
  const { data: jobsResponse } = useIndexingJobs(0, 50);

  // Auto-refresh logic: if we see any completed/failed job, we invalidate the documents query
  // to fetch the latest statuses ("ACTIVE" or "FAILED") instead of "INDEXING".
  // We keep track of finished jobs in a ref to only invalidate once per finished job.
  const [finishedJobs, setFinishedJobs] = useState<Set<number>>(new Set());

  useEffect(() => {
    if (!jobsResponse?.data) return;
    
    let shouldInvalidate = false;
    const newFinishedJobs = new Set(finishedJobs);

    jobsResponse.data.forEach((job) => {
      if ((job.status === "done" || job.status === "failed") && !finishedJobs.has(job.id)) {
        shouldInvalidate = true;
        newFinishedJobs.add(job.id);
      }
    });

    if (shouldInvalidate) {
      setFinishedJobs(newFinishedJobs);
      queryClient.invalidateQueries({ queryKey: adminKeys.documents });
    }
  }, [jobsResponse?.data, finishedJobs, queryClient]);

  const tableData = useMemo(() => {
    const docs = response?.data ?? [];
    if (statusFilter === "all") return docs;
    return docs.filter((d) => d.status === statusFilter);
  }, [response?.data, statusFilter]);

  const [editDoc, setEditDoc] = useState<DocumentData | null>(null);

  const handleDelete = (id: string, name: string) => {
    setDeleteConfirm({ id, name });
  };

  const handleEdit = (doc: DocumentData) => {
    setEditDoc(doc);
  };

  const handleConfirmDelete = () => {
    if (!deleteConfirm) return;
    const targetName = deleteConfirm.name;
    deleteMutation.mutate(deleteConfirm.id, {
      onError: (err: Error) => {
        setErrorBanner(err.message || `Gagal menghapus dokumen "${targetName}".`);
        setTimeout(() => setErrorBanner(null), 8000);
      },
    });
    setDeleteConfirm(null);
  };

  const columns = useDocumentColumns({
    onDelete: handleDelete,
    onEdit: handleEdit,
    deleteIsPending: deleteMutation.isPending,
    deleteVariables: deleteMutation.variables,
  });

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

  const hasFilter = !!(globalFilter || statusFilter !== "all");

  return (
    <>
      <div className="p-6 flex flex-col h-full overflow-hidden">
        {/* Page Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <div>
            <h1 className="font-serif text-2xl text-foreground">
              {t("doc.title")}
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              {t("doc.subtitle")}
            </p>
          </div>
          <button
            onClick={() => setIsModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-itb text-white dark:text-[#10233f] font-medium hover:opacity-90 active:opacity-80 transition-opacity shrink-0"
          >
            <Plus size={17} />
            {t("doc.upload")}
          </button>
        </div>

        {/* Success Banner */}
        {successBanner && (
          <div className="mb-4 p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl flex items-center gap-3 animate-in fade-in slide-in-from-top-2 duration-300">
            <CheckCircle2 size={18} className="text-emerald-600 dark:text-emerald-400 shrink-0" />
            <p className="text-sm text-emerald-700 dark:text-emerald-400 flex-1">
              <span className="font-semibold">{successBanner}</span> {" "}{t("doc.uploadedQueued")}
            </p>
            <button onClick={() => setSuccessBanner(null)} className="text-emerald-500/60 hover:text-emerald-600 dark:hover:text-emerald-400 transition-colors">
              <X size={16} />
            </button>
          </div>
        )}

        {/* Error Banner */}
        {errorBanner && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/30 rounded-xl flex items-center gap-3 animate-in fade-in slide-in-from-top-2 duration-300">
            <AlertCircle size={18} className="text-red-600 dark:text-red-400 shrink-0" />
            <p className="text-sm text-red-600 dark:text-red-400 flex-1">{errorBanner}</p>
            <button onClick={() => setErrorBanner(null)} className="text-red-500/60 hover:text-red-600 dark:hover:text-red-400 transition-colors">
              <X size={16} />
            </button>
          </div>
        )}

        {/* Toolbar */}
        <TableToolbar
          globalFilter={globalFilter}
          onGlobalFilterChange={setGlobalFilter}
          searchPlaceholder={t("doc.search")}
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
          entityLabel={t("common.entity.document")}
          loadingText={t("doc.loading")}
          errorText={t("doc.loadFailed")}
          emptyText={t("doc.empty")}
          emptyFilterText={t("doc.noMatch")}
          EmptyIcon={<FileText size={36} className="text-border-strong" />}
          renderCard={(row) => {
            const doc = row.original;
            return (
              <div
                key={doc.id}
                className={`bg-background rounded-2xl border border-bubble p-4 flex flex-col gap-3 ${STATUS_LEFT_BORDER[doc.status] ?? ""}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="p-2 bg-black/5 dark:bg-white/5 text-foreground-secondary rounded-lg shrink-0">
                      <FileText size={16} />
                    </div>
                    <div className="min-w-0">
                      <p className="font-semibold text-foreground truncate text-sm">
                        {doc.name}
                      </p>
                      <p className="text-xs text-muted-foreground truncate">
                        {doc.filename}
                      </p>
                    </div>
                  </div>
                  <div className="shrink-0">
                    <DocumentActionButtons
                      doc={doc}
                      onDelete={handleDelete}
                      onEdit={handleEdit}
                      deleteIsPending={deleteMutation.isPending}
                      deleteVariables={deleteMutation.variables}
                    />
                  </div>
                </div>
                <div className="flex items-center flex-wrap gap-2">
                  <span className="inline-flex px-2 py-1 rounded-md bg-subtle text-muted-foreground text-xs font-medium border border-border">
                    {doc.version}
                  </span>
                  {doc.year && (
                    <span className="inline-flex px-2 py-1 rounded-md bg-subtle text-muted-foreground text-xs font-medium border border-border">
                      {doc.year}
                    </span>
                  )}
                  {doc.category && (
                    <span className="text-xs text-muted-foreground bg-subtle border border-border px-2 py-1 rounded-md">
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
          entityLabel={t("common.entity.document")}
          loadingText={t("doc.loading")}
          errorText={t("doc.loadFailed")}
          emptyText={t("doc.empty")}
          emptyFilterText={t("doc.noMatch")}
          emptyActionHint={t("doc.emptyHint")}
          EmptyIcon={<FileText size={36} className="text-border-strong" />}
          colgroup={DOCUMENT_COLGROUP}
        />

        <UploadDocumentModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          onSuccess={(name) => {
            setSuccessBanner(name);
            setTimeout(() => setSuccessBanner(null), 5000);
          }}
        />

        {/* Mobile FAB */}
        <button
          onClick={() => setIsModalOpen(true)}
          className="fixed bottom-6 right-6 z-30 sm:hidden w-14 h-14 rounded-full bg-itb text-white dark:text-[#10233f] flex items-center justify-center shadow-lg hover:opacity-90 active:opacity-80 transition-opacity"
          aria-label={t("doc.upload")}
        >
          <Plus size={24} />
        </button>
      </div>

      <ConfirmDialog
        open={!!deleteConfirm}
        variant="danger"
        icon={<Trash2 size={18} />}
        title={t("doc.deleteTitle")}
        description={
          <>
            Apakah anda yakin ingin menghapus dokumen{" "}
            <span className="font-semibold text-foreground">
              {deleteConfirm?.name}
            </span>
            ? Dokumen ini akan dihapus dari pengetahuan bot dan tidak dapat dikembalikan.
          </>
        }
        confirmLabel={t("doc.deleteConfirm")}
        isPending={deleteMutation.isPending}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteConfirm(null)}
      />

      <EditDocumentModal
        key={editDoc?.id ?? ""}
        isOpen={!!editDoc}
        onClose={() => setEditDoc(null)}
        document={editDoc}
        onSuccess={() => {
          setSuccessBanner(`Metadata ${editDoc?.name} berhasil diupdate.`);
          setTimeout(() => setSuccessBanner(null), 5000);
        }}
      />
    </>
  );
};
