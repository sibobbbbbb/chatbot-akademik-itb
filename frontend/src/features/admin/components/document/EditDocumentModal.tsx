import { useState } from "react";
import { X, Save, AlertTriangle } from "lucide-react";
import { useUpdateDocument } from "../../api/useAdminQueries";
import type { DocumentData } from "../../types";

interface EditModalProps {
  isOpen: boolean;
  onClose: () => void;
  document: DocumentData | null;
  onSuccess?: () => void;
}

const INPUT_BASE =
  "w-full px-3 py-2.5 bg-subtle border text-foreground placeholder:text-faint-foreground rounded-lg outline-none transition-colors focus:ring-2 focus:ring-black/10 dark:focus:ring-white/10 focus:border-primary";
const INPUT_NORMAL = "border-border";

export const EditDocumentModal = ({
  isOpen,
  onClose,
  document,
  onSuccess,
}: EditModalProps) => {
  const updateMutation = useUpdateDocument();
  const [version, setVersion] = useState<string>(document?.version || "");
  const [year, setYear] = useState<string>(document?.year ? document.year.toString() : "");
  const [category, setCategory] = useState<string>(document?.category || "");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen || !document) return null;

  const handleClose = () => {
    if (updateMutation.isPending) return;
    onClose();
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!document) return;

    const metadata = {
      version: version.trim() || undefined,
      year: year ? parseInt(year, 10) : undefined,
      category: category.trim() || undefined,
    };

    updateMutation.mutate(
      { id: document.id, metadata },
      {
        onSuccess: () => {
          onSuccess?.();
          onClose();
        },
        onError: (err: unknown) => {
          const msg = err instanceof Error ? err.message : "Gagal mengupdate dokumen.";
          setErrorMsg(msg);
        },
      }
    );
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="edit-modal-title"
        className="bg-background border border-border rounded-2xl w-full max-w-sm shadow-xl animate-in fade-in zoom-in-95 duration-200"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-bubble">
          <h2 id="edit-modal-title" className="text-lg font-semibold text-foreground">
            Edit Metadata Dokumen
          </h2>
          <button
            onClick={handleClose}
            disabled={updateMutation.isPending}
            className="p-1.5 text-faint-foreground hover:text-muted-foreground rounded-lg hover:bg-subtle cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="px-5 py-4 space-y-4">
          <div className="p-3 bg-subtle border border-border rounded-xl mb-2">
            <p className="text-xs text-muted-foreground mb-1">Dokumen:</p>
            <p className="text-sm font-semibold text-foreground truncate">
              {document.name}
            </p>
          </div>

          {errorMsg && (
            <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2">
              <AlertTriangle size={14} className="text-red-600 dark:text-red-400 mt-0.5 shrink-0" />
              <p className="text-sm text-red-600 dark:text-red-400">{errorMsg}</p>
            </div>
          )}

          <div className="space-y-4">
            <div>
              <label htmlFor="edit-version" className="block text-sm font-medium text-foreground-secondary mb-1.5">
                Versi <span className="text-faint-foreground font-normal text-xs">(Opsional)</span>
              </label>
              <input
                id="edit-version"
                type="text"
                value={version}
                onChange={(e) => setVersion(e.target.value)}
                className={`${INPUT_BASE} ${INPUT_NORMAL}`}
                placeholder="e.g: v1, v2"
              />
            </div>
            <div>
              <label htmlFor="edit-year" className="block text-sm font-medium text-foreground-secondary mb-1.5">
                Tahun <span className="text-faint-foreground font-normal text-xs">(Opsional)</span>
              </label>
              <input
                id="edit-year"
                type="number"
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className={`${INPUT_BASE} ${INPUT_NORMAL}`}
                placeholder="e.g: 2024"
              />
            </div>
            <div>
              <label htmlFor="edit-category" className="block text-sm font-medium text-foreground-secondary mb-1.5">
                Kategori <span className="text-faint-foreground font-normal text-xs">(Opsional)</span>
              </label>
              <input
                id="edit-category"
                type="text"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className={`${INPUT_BASE} ${INPUT_NORMAL}`}
                placeholder="e.g: Akademik"
              />
            </div>
          </div>

          {/* Actions */}
          <div className="pt-4 flex gap-3 border-t border-bubble mt-6">
            <button
              type="button"
              onClick={handleClose}
              disabled={updateMutation.isPending}
              className="flex-1 px-4 py-2 bg-subtle border border-border text-muted-foreground rounded-xl hover:bg-bubble font-medium transition-colors cursor-pointer disabled:opacity-50"
            >
              Batal
            </button>
            <button
              type="submit"
              disabled={updateMutation.isPending}
              className="flex-1 px-4 py-2 bg-primary hover:bg-primary-hover text-primary-foreground rounded-xl font-medium transition-colors cursor-pointer disabled:opacity-50 flex justify-center items-center gap-2"
            >
              {updateMutation.isPending ? (
                <>
                  <span className="w-4 h-4 border-2 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
                  Menyimpan...
                </>
              ) : (
                <>
                  <Save size={16} />
                  Simpan
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
