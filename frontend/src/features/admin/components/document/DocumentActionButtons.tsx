import { Loader2, Trash2 } from "lucide-react";
import type { DocumentData } from "../../types";

export interface DocumentActionButtonsProps {
  doc: DocumentData;
  onDelete: (id: string, name: string) => void;
  deleteIsPending: boolean;
  deleteVariables: string | undefined;
}

export const DocumentActionButtons = ({
  doc,
  onDelete,
  deleteIsPending,
  deleteVariables,
}: DocumentActionButtonsProps) => {
  const { status } = doc;

  if (
    status === "INDEXING" ||
    status === "PENDING_SUPERSESSION" ||
    status === "SUPERSEDED"
  ) {
    return null;
  }

  const isDeleting = deleteIsPending && deleteVariables === doc.id;

  return (
    <div className="flex flex-col items-center gap-1">
      <button
        onClick={() => onDelete(doc.id, doc.name)}
        disabled={isDeleting}
        title="Delete document"
        className="p-2 text-[#71717a] hover:text-red-300 hover:bg-red-500/10 rounded-lg transition-colors disabled:opacity-40"
      >
        {isDeleting ? (
          <Loader2 size={16} className="animate-spin" />
        ) : (
          <Trash2 size={16} />
        )}
      </button>
      {status === "FAILED" && (
        <p className="text-[10px] text-[#71717a] text-center leading-tight max-w-[90px]">
          Indexing failed. Delete and re-upload to retry.
        </p>
      )}
    </div>
  );
};
