import { useState } from "react";
import { X, Upload, FileText, AlertTriangle } from "lucide-react";
import { useUploadDocument, useDocuments } from "../../api/useAdminQueries";
import { type AccessLevel } from "../../types";
import { APP_COLORS } from "@/utils/constants";

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const UploadDocumentModal = ({ isOpen, onClose }: UploadModalProps) => {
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
        setFile(null);
        setName("");
        setVersion("");
        setYear("");
        setCategory("");
        setReplacesId(null);
        setShowConfirm(false);
        setErrorMsg(null);
        onClose();
      },
      onError: (err: unknown) => {
        const msg =
          err instanceof Error
            ? err.message
            : "Upload failed. Please try again.";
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

  // ── Confirmation view ───────────────────────────────────────────
  if (showConfirm && replacesDoc) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
        <div className="bg-[#111111] border border-[#333333] rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
          <div className="p-6 flex flex-col gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-amber-500/20 rounded-xl shrink-0">
                <AlertTriangle size={22} className="text-amber-300" />
              </div>
              <h2 className="text-lg font-semibold text-white">
                Confirm Supersession
              </h2>
            </div>

            <p className="text-sm text-[#a1a1aa]">
              You are about to supersede:{" "}
              <span className="font-semibold text-white">
                {replacesDoc.name} ({replacesDoc.version ?? "-"})
              </span>
            </p>
            <p className="text-xs text-[#71717a]">
              This document will be marked as{" "}
              <span className="font-semibold text-[#a1a1aa]">SUPERSEDED</span> and will no
              longer be retrievable by users.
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
                  className="flex-1 px-4 py-2 bg-[#1a1a1a] border border-[#333333] text-[#a1a1aa] rounded-xl hover:bg-[#222222] font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Back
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
                  {uploadMutation.isPending ? "Uploading..." : "Confirm Supersede"}
                </button>
              </div>
              {uploadMutation.isPending && (
                <p className="text-xs text-center text-[#71717a]">
                  Please wait, indexing in progress...
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ── Main form view ──────────────────────────────────────────────
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
      <div className="bg-[#111111] border border-[#333333] rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
        <div className="flex items-center justify-between p-4 border-b border-[#222222]">
          <h2 className="text-lg font-semibold text-white">
            Upload New Document
          </h2>
          <button
            onClick={handleClose}
            disabled={uploadMutation.isPending}
            className="p-1 text-[#71717a] hover:text-[#a1a1aa] rounded-lg hover:bg-[#1a1a1a] disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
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
              Document File (PDF/XLSX) <span className="text-red-400">*</span>
            </label>
            <label className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-[#333333] border-dashed rounded-xl hover:border-[#06b6d4]/60 bg-[#1a1a1a] cursor-pointer group transition-colors">
              <div className="space-y-2 text-center">
                <FileText className="mx-auto h-12 w-12 text-[#71717a] group-hover:text-[#06b6d4] transition-colors" />
                <div className="text-sm text-[#a1a1aa]">
                  <span className="font-medium text-[#a1a1aa] group-hover:text-[#06b6d4] transition-colors">
                    Choose file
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
                <p className="text-xs text-[#71717a]">
                  {file ? (
                    <span className="font-semibold text-[#06b6d4]">{file.name}</span>
                  ) : (
                    "Max file size: 10MB. Supported formats: PDF, XLSX."
                  )}
                </p>
              </div>
            </label>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Name / Title <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => { setName(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#1a1a1a] border border-[#333333] text-[#e4e4e7] placeholder:text-[#71717a] rounded-lg focus:ring-2 focus:ring-[#06b6d4]/40 focus:border-[#06b6d4] outline-none transition-colors"
                placeholder="e.g: Panduan Akademik"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Version <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                required
                value={version}
                onChange={(e) => { setVersion(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#1a1a1a] border border-[#333333] text-[#e4e4e7] placeholder:text-[#71717a] rounded-lg focus:ring-2 focus:ring-[#06b6d4]/40 focus:border-[#06b6d4] outline-none transition-colors"
                placeholder="e.g: v1, v2"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Year (Optional)
              </label>
              <input
                type="number"
                value={year}
                onChange={(e) => { setYear(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#1a1a1a] border border-[#333333] text-[#e4e4e7] placeholder:text-[#71717a] rounded-lg outline-none focus:ring-2 focus:ring-[#06b6d4]/40 focus:border-[#06b6d4] transition-colors"
                placeholder="e.g: 2024"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1">
                Category (Optional)
              </label>
              <input
                type="text"
                value={category}
                onChange={(e) => { setCategory(e.target.value); clearError(); }}
                className="w-full px-3 py-2 bg-[#1a1a1a] border border-[#333333] text-[#e4e4e7] placeholder:text-[#71717a] rounded-lg outline-none focus:ring-2 focus:ring-[#06b6d4]/40 focus:border-[#06b6d4] transition-colors"
                placeholder="e.g: Akademik"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-200 mb-1">
              Replaces Document (Optional)
            </label>
            <select
              value={replacesId ?? ""}
              onChange={(e) => { setReplacesId(e.target.value || null); clearError(); }}
              className="w-full px-3 py-2 bg-[#1a1a1a] border border-[#333333] text-[#e4e4e7] rounded-lg outline-none focus:ring-2 focus:ring-[#06b6d4]/40 focus:border-[#06b6d4] transition-colors"
            >
              <option value="" className="bg-[#1a1a1a]">New Document</option>
              {activeDocs.map((doc) => (
                <option key={doc.id} value={doc.id} className="bg-[#1a1a1a]">
                  {doc.name} ({doc.version ?? "-"}{doc.year ? `, ${doc.year}` : ""})
                </option>
              ))}
            </select>
            {replacesDoc && (
              <div className="mt-2 flex items-start gap-2 p-2.5 bg-amber-500/10 border border-amber-500/30 rounded-lg">
                <AlertTriangle size={14} className="text-amber-300 mt-0.5 shrink-0" />
                <p className="text-xs text-amber-300">
                  This will supersede{" "}
                  <span className="font-semibold">{replacesDoc.name}</span>. It
                  will no longer be retrievable by users.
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
                className="flex-1 px-4 py-2 bg-[#1a1a1a] border border-[#333333] text-[#a1a1aa] rounded-xl hover:bg-[#222222] font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Cancel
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
                {uploadMutation.isPending ? "Uploading..." : "Upload & Index"}
              </button>
            </div>
            {uploadMutation.isPending && (
              <p className="text-xs text-center text-[#71717a]">
                Please wait, indexing in progress...
              </p>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};
