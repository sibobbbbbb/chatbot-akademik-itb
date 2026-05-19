import { Loader2, Trash2, Edit } from "lucide-react";
import type { DocumentData } from "../../types";

export interface DocumentActionButtonsProps {
  doc: DocumentData;
  onDelete: (id: string, name: string) => void;
  onEdit?: (doc: DocumentData) => void;
  deleteIsPending: boolean;
  deleteVariables: string | undefined;
}

export const DocumentActionButtons = ({
  doc,
  onDelete,
  onEdit,
  deleteIsPending,
  deleteVariables,
}: DocumentActionButtonsProps) => {
  const { status } = doc;

  // Block all actions while mid-process transitions are happening.
  // SUPERSEDED is intentionally excluded here — deleting a superseded doc is allowed
  // since its vectors have already been removed from ChromaDB during supersession.
  if (status === "INDEXING" || status === "PENDING_SUPERSESSION" || status === "SUPERSEDED") {
    return null;
  }

  const isDeleting = deleteIsPending && deleteVariables === doc.id;

  return (
    <div className="flex flex-col items-center gap-1">
      {doc.status === "ACTIVE" && onEdit && (
        <button
          onClick={() => onEdit(doc)}
          title="Edit metadata dokumen"
          className="p-2 text-[#5a7080] hover:text-[#2d9596] hover:bg-[#2d9596]/10 rounded-lg transition-colors"
        >
          <Edit size={16} />
        </button>
      )}
      <button
        onClick={() => onDelete(doc.id, doc.name)}
        disabled={isDeleting}
        title="Hapus dokumen"
        className="p-2 text-[#5a7080] hover:text-red-300 hover:bg-red-500/10 rounded-lg transition-colors disabled:opacity-40"
      >
        {isDeleting ? (
          <Loader2 size={16} className="animate-spin" />
        ) : (
          <Trash2 size={16} />
        )}
      </button>
      {status === "FAILED" && (
        <p className="text-[10px] text-[#5a7080] text-center leading-tight max-w-[90px]">
          Pengindeksan gagal. Hapus dan upload ulang untuk mencoba lagi.
        </p>
      )}
    </div>
  );
};
