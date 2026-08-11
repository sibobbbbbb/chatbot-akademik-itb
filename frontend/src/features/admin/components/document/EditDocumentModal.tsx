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
  "w-full px-3 py-2.5 bg-[#f4f4f4] border text-[#0d0d0d] placeholder:text-[#9ca3af] rounded-lg outline-none transition-colors focus:ring-2 focus:ring-black/10 focus:border-[#171717]";
const INPUT_NORMAL = "border-[#e3e3e3]";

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
        className="bg-white border border-[#e3e3e3] rounded-2xl w-full max-w-sm shadow-xl animate-in fade-in zoom-in-95 duration-200"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-[#ececec]">
          <h2 id="edit-modal-title" className="text-lg font-semibold text-[#0d0d0d]">
            Edit Metadata Dokumen
          </h2>
          <button
            onClick={handleClose}
            disabled={updateMutation.isPending}
            className="p-1.5 text-[#9ca3af] hover:text-[#6b7280] rounded-lg hover:bg-[#f4f4f4] cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="px-5 py-4 space-y-4">
          <div className="p-3 bg-[#f4f4f4] border border-[#e3e3e3] rounded-xl mb-2">
            <p className="text-xs text-[#6b7280] mb-1">Dokumen:</p>
            <p className="text-sm font-semibold text-[#0d0d0d] truncate">
              {document.name}
            </p>
          </div>

          {errorMsg && (
            <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2">
              <AlertTriangle size={14} className="text-red-600 mt-0.5 shrink-0" />
              <p className="text-sm text-red-600">{errorMsg}</p>
            </div>
          )}

          <div className="space-y-4">
            <div>
              <label htmlFor="edit-version" className="block text-sm font-medium text-[#374151] mb-1.5">
                Versi <span className="text-[#9ca3af] font-normal text-xs">(Opsional)</span>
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
              <label htmlFor="edit-year" className="block text-sm font-medium text-[#374151] mb-1.5">
                Tahun <span className="text-[#9ca3af] font-normal text-xs">(Opsional)</span>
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
              <label htmlFor="edit-category" className="block text-sm font-medium text-[#374151] mb-1.5">
                Kategori <span className="text-[#9ca3af] font-normal text-xs">(Opsional)</span>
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
          <div className="pt-4 flex gap-3 border-t border-[#ececec] mt-6">
            <button
              type="button"
              onClick={handleClose}
              disabled={updateMutation.isPending}
              className="flex-1 px-4 py-2 bg-[#f4f4f4] border border-[#e3e3e3] text-[#6b7280] rounded-xl hover:bg-[#ececec] font-medium transition-colors cursor-pointer disabled:opacity-50"
            >
              Batal
            </button>
            <button
              type="submit"
              disabled={updateMutation.isPending}
              className="flex-1 px-4 py-2 bg-[#171717] hover:bg-[#2a2a2a] text-white rounded-xl font-medium transition-colors cursor-pointer disabled:opacity-50 flex justify-center items-center gap-2"
            >
              {updateMutation.isPending ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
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
