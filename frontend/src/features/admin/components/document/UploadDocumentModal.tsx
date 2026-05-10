import { useState, useEffect } from "react";
import { X, Upload, FileText, AlertTriangle, CheckCircle2, File } from "lucide-react";
import { useUploadDocument, useDocuments } from "../../api/useAdminQueries";
import { type AccessLevel } from "../../types";


interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (documentName: string) => void;
}

const formatFileSize = (bytes: number) => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

export const UploadDocumentModal = ({ isOpen, onClose, onSuccess }: UploadModalProps) => {
  const uploadMutation = useUploadDocument();
  const { data: docsResponse } = useDocuments();
  const activeDocs = (docsResponse?.data ?? []).filter((d) => d.status === "ACTIVE");

  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [version, setVersion] = useState("");
  const [year, setYear] = useState<string>("");
  const [category, setCategory] = useState("");
  const accessLevel: AccessLevel = "public";
  const [replacesId, setReplacesId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showConfirm, setShowConfirm] = useState(false);
  const [showSuccess, setShowSuccess] = useState(false);

  useEffect(() => {
    if (showSuccess) {
      const t = setTimeout(() => {
        setShowSuccess(false);
        onClose();
      }, 2000);
      return () => clearTimeout(t);
    }
  }, [showSuccess, onClose]);

  if (!isOpen) return null;

  const replacesDoc = activeDocs.find((d) => d.id === replacesId) ?? null;

  const clearError = () => setErrorMsg(null);

  const handleClose = () => {
    if (uploadMutation.isPending) return;
    onClose();
  };

  const submitForm = () => {
    if (!file || !name || !version) return;

    const formData = new FormData();
    formData.append("file", file);
    formData.append("name", name);
    formData.append("version", version);
    formData.append("access_level", accessLevel);
    if (year) formData.append("year", year);
    if (category) formData.append("category", category);
    if (replacesId) formData.append("replaces_id", replacesId);

    uploadMutation.mutate(formData, {
      onSuccess: () => {
        const uploadedName = name;
        setFile(null);
        setName("");
        setVersion("");
        setYear("");
        setCategory("");
        setReplacesId(null);
        setShowConfirm(false);
        setErrorMsg(null);
        setShowSuccess(true);
        onSuccess?.(uploadedName);
      },
      onError: (err: unknown) => {
        const msg =
          err instanceof Error
            ? err.message
            : "Upload gagal. Silahkan coba lagi.";
        setErrorMsg(msg);
        setShowConfirm(false);
      },
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !name || !version) return;
    if (replacesId && replacesDoc) {
      setShowConfirm(true);
      return;
    }
    submitForm();
  };

  // Success view
  if (showSuccess) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
        <div className="bg-[#111822] border border-[#1e2d3d] rounded-2xl w-full max-w-sm overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
          <div className="p-8 flex flex-col items-center gap-4 text-center">
            <div className="w-16 h-16 rounded-full bg-emerald-500/20 flex items-center justify-center">
              <CheckCircle2 size={32} className="text-emerald-400" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white">Upload Berhasil!</h2>
              <p className="text-sm text-[#8a9bb0] mt-1">Dokumen menunggu untuk diindeks.</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Confirmation view
  if (showConfirm && replacesDoc) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
        <div className="bg-[#111822] border border-[#1e2d3d] rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
          <div className="p-6 flex flex-col gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-amber-500/20 rounded-xl shrink-0">
                <AlertTriangle size={22} className="text-amber-300" />
              </div>
              <h2 className="text-lg font-semibold text-white">
                Konfirmasi Penggantian Dokumen
              </h2>
            </div>

            <p className="text-sm text-[#8a9bb0]">
              Anda akan menggantikan dokumen:{" "}
              <span className="font-semibold text-white">
                {replacesDoc.name} ({replacesDoc.version ?? "-"})
              </span>
            </p>
            <p className="text-xs text-[#5a7080]">
              Dokumen ini akan ditandai sebagai{" "}
              <span className="font-semibold text-[#8a9bb0]">DIGANTIKAN</span> dan tidak lagi bisa diakses pengguna.
            </p>

            {errorMsg && (
              <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2">
                <AlertTriangle size={14} className="text-red-300 mt-0.5 shrink-0" />
                <p className="text-sm text-red-300">{errorMsg}</p>
              </div>
            )}

            <div className="flex flex-col gap-2 pt-2">
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setShowConfirm(false)}
                  disabled={uploadMutation.isPending}
                  className="flex-1 px-4 py-2 bg-[#162030] border border-[#1e2d3d] text-[#8a9bb0] rounded-xl hover:bg-[#192435] font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Kembali
                </button>
                <button
                  type="button"
                  onClick={submitForm}
                  disabled={uploadMutation.isPending}
                  className="flex-1 px-4 py-2 bg-[#1e3a5f] hover:bg-[#1e3a5f]/80 text-white rounded-xl font-medium transition-colors disabled:opacity-50 flex justify-center items-center gap-2"
                >
                  {uploadMutation.isPending && (
                    <span className="loading loading-spinner loading-sm" />
                  )}
                  {uploadMutation.isPending ? "Mengupload..." : "Ya, Gantikan"}
                </button>
              </div>
              {uploadMutation.isPending && (
                <p className="text-xs text-center text-[#5a7080]">
                  Mohon tunggu, pengindeksan sedang berjalan...
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Main form view
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
      <div className="bg-[#111822] border border-[#1e2d3d] rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
        <div className="flex items-center justify-between p-4 border-b border-[#192435]">
          <div>
            <h2 className="text-lg font-semibold text-white">Upload Dokumen Baru</h2>
            {/* Step indicator */}
            <div className="flex items-center gap-1.5 mt-1">
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${!showConfirm ? "bg-[#1e3a5f] text-[#2d9596]" : "text-[#5a7080]"}`}>1 Isi Form</span>
              <span className="text-[#3a4d5e] text-xs">→</span>
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${showConfirm ? "bg-[#1e3a5f] text-[#2d9596]" : "text-[#5a7080]"}`}>2 Konfirmasi</span>
            </div>
          </div>
          <button
            onClick={handleClose}
            disabled={uploadMutation.isPending}
            className="p-1 text-[#5a7080] hover:text-[#8a9bb0] rounded-lg hover:bg-[#162030] disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          {errorMsg && (
            <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-start gap-2">
              <AlertTriangle size={14} className="text-red-300 mt-0.5 shrink-0" />
              <p className="text-sm text-red-300">{errorMsg}</p>
            </div>
          )}

          {/* File Input */}
          <div>
            <label className="block text-sm font-medium text-zinc-200 mb-1">
              File Dokumen (PDF/XLSX) <span className="text-red-400">*</span>
            </label>
            <label className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-[#1e2d3d] border-dashed rounded-xl hover:border-[#2d9596]/60 bg-[#162030] cursor-pointer group transition-colors">
              <div className="space-y-2 text-center">
                <FileText className="mx-auto h-12 w-12 text-[#5a7080] group-hover:text-[#2d9596] transition-colors" />
                <div className="text-sm text-[#8a9bb0]">
                  <span className="font-medium text-[#8a9bb0] group-hover:text-[#2d9596] transition-colors">
                    Pilih file
                  </span>
                  <input
                    type="file"
                    className="sr-only"
                    accept=".pdf,.xlsx"
                    onChange={(e) => {
                      setFile(e.target.files?.[0] || null);
                      clearError();
                    }}
                    required
                  />
                </div>
                {file ? (
                  <div className="flex items-center gap-2 bg-[#111822] border border-[#1e3a5f]/40 rounded-lg px-3 py-2 mt-1">
                    <File size={14} className="text-[#2d9596] shrink-0" />
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-[#2d9596] truncate">{file.name}</p>
                      <p className="text-[10px] text-[#5a7080]">{formatFileSize(file.size)} • {file.name.split('.').pop()?.toUpperCase()}</p>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-[#5a7080]">Maks 10MB. Format: PDF, XLSX.</p>
                )}
              </div>
            </label>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Nama / Judul <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => { setName(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] placeholder:text-[#5a7080] rounded-lg focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596] outline-none transition-colors"
                placeholder="e.g: Panduan Akademik"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Versi <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                required
                value={version}
                onChange={(e) => { setVersion(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] placeholder:text-[#5a7080] rounded-lg focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596] outline-none transition-colors"
                placeholder="e.g: v1, v2"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Tahun (Opsional)
              </label>
              <input
                type="number"
                value={year}
                onChange={(e) => { setYear(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] placeholder:text-[#5a7080] rounded-lg outline-none focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596] transition-colors"
                placeholder="e.g: 2024"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Kategori (Opsional)
              </label>
              <input
                type="text"
                value={category}
                onChange={(e) => { setCategory(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] placeholder:text-[#5a7080] rounded-lg outline-none focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596] transition-colors"
                placeholder="e.g: Akademik"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-200 mb-1">
              Menggantikan Dokumen (Opsional)
            </label>
            <select
              value={replacesId ?? ""}
              onChange={(e) => { setReplacesId(e.target.value || null); clearError(); }}
              className="w-full px-3 py-2 bg-[#162030] border border-[#1e2d3d] text-[#c8c0b4] rounded-lg outline-none focus:ring-2 focus:ring-[#2d9596]/40 focus:border-[#2d9596] transition-colors"
            >
              <option value="" className="bg-[#162030]">Dokumen Baru</option>
              {activeDocs.map((doc) => (
                <option key={doc.id} value={doc.id} className="bg-[#162030]">
                  {doc.name} ({doc.version ?? "-"}{doc.year ? `, ${doc.year}` : ""})
                </option>
              ))}
            </select>
            {replacesDoc && (
              <div className="mt-2 flex items-start gap-2 p-2.5 bg-amber-500/10 border border-amber-500/30 rounded-lg">
                <AlertTriangle size={14} className="text-amber-300 mt-0.5 shrink-0" />
                <p className="text-xs text-amber-300">
                  Dokumen ini akan menggantikan{" "}
                  <span className="font-semibold">{replacesDoc.name}</span> dan tidak lagi bisa diakses pengguna.
                </p>
              </div>
            )}
          </div>

          <div className="pt-4 flex flex-col gap-2">
            <div className="flex gap-3">
              <button
                type="button"
                onClick={handleClose}
                disabled={uploadMutation.isPending}
                className="flex-1 px-4 py-2 bg-[#162030] border border-[#1e2d3d] text-[#8a9bb0] rounded-xl hover:bg-[#192435] font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Batal
              </button>
              <button
                type="submit"
                disabled={uploadMutation.isPending || !file}
                className="flex-1 px-4 py-2 bg-[#1e3a5f] hover:bg-[#1e3a5f]/80 text-white rounded-xl font-medium transition-colors disabled:opacity-50 flex justify-center items-center gap-2"
              >
                {uploadMutation.isPending ? (
                  <span className="loading loading-spinner loading-sm" />
                ) : (
                  <Upload size={18} />
                )}
                {uploadMutation.isPending ? "Mengupload..." : "Upload & Indeks"}
              </button>
            </div>
            {uploadMutation.isPending && (
              <p className="text-xs text-center text-[#5a7080]">
                Mohon tunggu, pengindeksan sedang berjalan...
              </p>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};
