import { useI18n } from "@/lib/i18n-context";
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
  const { t } = useI18n();
  const { status } = doc;

  // Block all actions while mid-process transitions are happening.
  // SUPERSEDED is intentionally excluded here — deleting a superseded doc is allowed
  // since its vectors have already been removed from ChromaDB during supersession.
  if (status === "INDEXING" || status === "PENDING_SUPERSESSION") {
    return null;
  }

  const isDeleting = deleteIsPending && deleteVariables === doc.id;

  return (
    <div className="flex flex-col items-center gap-1">
      {doc.status === "ACTIVE" && onEdit && (
        <button
          onClick={() => onEdit(doc)}
          title={t("doc.editTooltip")}
          className="p-2 text-faint-foreground hover:text-foreground hover:bg-black/5 dark:hover:bg-white/5 rounded-lg transition-colors"
        >
          <Edit size={16} />
        </button>
      )}
      <button
        onClick={() => onDelete(doc.id, doc.name)}
        disabled={isDeleting}
        title={t("doc.deleteTooltip")}
        className="p-2 text-faint-foreground hover:text-red-600 dark:hover:text-red-400 hover:bg-red-500/10 dark:hover:bg-red-500/15 rounded-lg transition-colors disabled:opacity-40"
      >
        {isDeleting ? (
          <Loader2 size={16} className="animate-spin" />
        ) : (
          <Trash2 size={16} />
        )}
      </button>
      {status === "FAILED" && (
        <p className="text-[10px] text-faint-foreground text-center leading-tight max-w-22.5">
          Pengindeksan gagal. Hapus dan upload ulang untuk mencoba lagi.
        </p>
      )}
    </div>
  );
};
