import { useState } from "react";
import { X, Save, AlertTriangle } from "lucide-react";
import { Modal } from "@/components/Modal";
import { useI18n } from "@/lib/i18n-context";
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
  const { t } = useI18n();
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
          const msg = err instanceof Error ? err.message : t("edit.failed");
          setErrorMsg(msg);
        },
      }
    );
  };

  return (
    <Modal
      open={isOpen}
      onClose={handleClose}
      dismissable={!updateMutation.isPending}
      labelledBy="edit-modal-title"
      size="sm"
    >
      <>
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-border">
          <h2 id="edit-modal-title" className="font-serif text-lg text-foreground">
            {t("edit.title")}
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
            <p className="text-xs text-muted-foreground mb-1">{t("edit.documentLabel")}</p>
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
                {t("upload.version")} <span className="text-faint-foreground font-normal text-xs">{t("common.optional")}</span>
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
                {t("upload.year")} <span className="text-faint-foreground font-normal text-xs">{t("common.optional")}</span>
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
                {t("upload.category")} <span className="text-faint-foreground font-normal text-xs">{t("common.optional")}</span>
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
          <div className="pt-4 flex justify-end gap-2 border-t border-border mt-6">
            <button
              type="button"
              onClick={handleClose}
              disabled={updateMutation.isPending}
              className="px-4 py-2 border border-border text-foreground-secondary rounded-lg hover:bg-surface font-medium transition-colors cursor-pointer disabled:opacity-50"
            >
              {t("common.cancel")}
            </button>
            <button
              type="submit"
              disabled={updateMutation.isPending}
              className="px-4 py-2 bg-itb hover:opacity-90 text-white dark:text-[#10233f] rounded-lg font-medium transition-colors cursor-pointer disabled:opacity-50 flex justify-center items-center gap-2"
            >
              {updateMutation.isPending ? (
                <>
                  <span className="w-4 h-4 border-2 border-current/30 border-t-current rounded-full animate-spin" />
                  {t("common.saving")}
                </>
              ) : (
                <>
                  <Save size={16} />
                  {t("common.save")}
                </>
              )}
            </button>
          </div>
        </form>
      </>
    </Modal>
  );
};
