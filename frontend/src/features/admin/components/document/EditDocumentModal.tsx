import { useState, useEffect } from "react";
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
  "w-full px-3 py-2.5 bg-[#162030] border text-[#c8c0b4] placeholder:text-[#5a7080] rounded-lg outline-none transition-colors focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596]";
const INPUT_NORMAL = "border-[#1e2d3d]";

export const EditDocumentModal = ({
  isOpen,
  onClose,
  document,
  onSuccess,
}: EditModalProps) => {
  const updateMutation = useUpdateDocument();
  const [version, setVersion] = useState<string>("");
  const [year, setYear] = useState<string>("");
  const [category, setCategory] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (document) {
      setVersion(document.version || "");
      setYear(document.year ? document.year.toString() : "");
      setCategory(document.category || "");
      setErrorMsg(null);
    }
  }, [document, isOpen]);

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
        className="bg-[#111822] border border-[#1e2d3d] rounded-2xl w-full max-w-sm shadow-xl animate-in fade-in zoom-in-95 duration-200"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-[#192435]">
          <h2 id="edit-modal-title" className="text-lg font-semibold text-white">
            Edit Metadata Dokumen
          </h2>
          <button
            onClick={handleClose}
            disabled={updateMutation.isPending}
            className="p-1.5 text-[#5a7080] hover:text-[#8a9bb0] rounded-lg hover:bg-[#162030] cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="px-5 py-4 space-y-4">
          <div className="p-3 bg-[#162030] border border-[#1e2d3d] rounded-xl mb-2">
            <p className="text-xs text-[#5a7080] mb-1">Dokumen:</p>
            <p className="text-sm font-semibold text-white truncate">
              {document.name}
            </p>
          </div>

          {errorMsg && (
            <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2">
              <AlertTriangle size={14} className="text-red-300 mt-0.5 shrink-0" />
              <p className="text-sm text-red-300">{errorMsg}</p>
            </div>
          )}

          <div className="space-y-4">
            <div>
              <label htmlFor="edit-version" className="block text-sm font-medium text-zinc-200 mb-1.5">
                Versi <span className="text-[#5a7080] font-normal text-xs">(Opsional)</span>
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
              <label htmlFor="edit-year" className="block text-sm font-medium text-zinc-200 mb-1.5">
                Tahun <span className="text-[#5a7080] font-normal text-xs">(Opsional)</span>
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
              <label htmlFor="edit-category" className="block text-sm font-medium text-zinc-200 mb-1.5">
                Kategori <span className="text-[#5a7080] font-normal text-xs">(Opsional)</span>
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
          <div className="pt-4 flex gap-3 border-t border-[#192435] mt-6">
            <button
              type="button"
              onClick={handleClose}
              disabled={updateMutation.isPending}
              className="flex-1 px-4 py-2 bg-[#162030] border border-[#1e2d3d] text-[#8a9bb0] rounded-xl hover:bg-[#192435] font-medium transition-colors cursor-pointer disabled:opacity-50"
            >
              Batal
            </button>
            <button
              type="submit"
              disabled={updateMutation.isPending}
              className="flex-1 px-4 py-2 bg-[#1e3a5f] hover:bg-[#1e3a5f]/80 text-white rounded-xl font-medium transition-colors cursor-pointer disabled:opacity-50 flex justify-center items-center gap-2"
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
