import { Loader2, ToggleLeft, ToggleRight, Trash2 } from "lucide-react";
import type { DocumentData } from "../../types";

export interface DocumentActionButtonsProps {
  doc: DocumentData;
  onToggle: (id: string, activate: boolean) => void;
  onDelete: (id: string, name: string) => void;
  toggleIsPending: boolean;
  toggleVariables: { id: string; activate: boolean } | undefined;
  deleteIsPending: boolean;
  deleteVariables: string | undefined;
}

export const DocumentActionButtons = ({
  doc,
  onToggle,
  onDelete,
  toggleIsPending,
  toggleVariables,
  deleteIsPending,
  deleteVariables,
}: DocumentActionButtonsProps) => {
  const isToggling = toggleIsPending && toggleVariables?.id === doc.id;
  const isDeleting = deleteIsPending && deleteVariables === doc.id;
  const isBusy = isToggling || isDeleting;

  return (
    <div className="flex items-center gap-1">
      {/* Toggle active/inactive */}
      <button
        onClick={() => onToggle(doc.id, !doc.is_active)}
        disabled={isBusy}
        title={doc.is_active ? "Deactivate document" : "Activate document"}
        className={`p-2 rounded-lg transition-colors disabled:opacity-40 ${
          doc.is_active
            ? "text-emerald-500 hover:text-emerald-700 hover:bg-emerald-50"
            : "text-gray-400 hover:text-emerald-600 hover:bg-emerald-50"
        }`}
      >
        {isToggling ? (
          <Loader2 size={16} className="animate-spin" />
        ) : doc.is_active ? (
          <ToggleRight size={18} />
        ) : (
          <ToggleLeft size={18} />
        )}
      </button>

      {/* Delete */}
      <button
        onClick={() => onDelete(doc.id, doc.name)}
        disabled={isBusy}
        title="Delete document"
        className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-40"
      >
        {isDeleting ? (
          <Loader2 size={16} className="animate-spin" />
        ) : (
          <Trash2 size={16} />
        )}
      </button>
    </div>
  );
};
