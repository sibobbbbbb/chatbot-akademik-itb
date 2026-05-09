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
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
        <div className="bg-white rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
          <div className="p-6 flex flex-col gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-amber-100 rounded-xl shrink-0">
                <AlertTriangle size={22} className="text-amber-600" />
              </div>
              <h2 className="text-lg font-semibold text-gray-800">
                Confirm Supersession
              </h2>
            </div>

            <p className="text-sm text-gray-600">
              You are about to supersede:{" "}
              <span className="font-semibold text-gray-800">
                {replacesDoc.name} ({replacesDoc.version ?? "-"})
              </span>
            </p>
            <p className="text-xs text-gray-500">
              This document will be marked as{" "}
              <span className="font-semibold">SUPERSEDED</span> and will no
              longer be retrievable by users.
            </p>

            {errorMsg && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2">
                <AlertTriangle size={14} className="text-red-500 mt-0.5 shrink-0" />
                <p className="text-sm text-red-700">{errorMsg}</p>
              </div>
            )}

            <div className="flex flex-col gap-2 pt-2">
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setShowConfirm(false)}
                  disabled={uploadMutation.isPending}
                  className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-xl hover:bg-gray-200 font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Back
                </button>
                <button
                  type="button"
                  onClick={submitForm}
                  disabled={uploadMutation.isPending}
                  className="flex-1 px-4 py-2 text-white rounded-xl font-medium transition-colors disabled:opacity-50 flex justify-center items-center gap-2"
                  style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
                >
                  {uploadMutation.isPending && (
                    <span className="loading loading-spinner loading-sm" />
                  )}
                  {uploadMutation.isPending ? "Uploading..." : "Confirm Supersede"}
                </button>
              </div>
              {uploadMutation.isPending && (
                <p className="text-xs text-center text-gray-400">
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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-white rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
        <div className="flex items-center justify-between p-4 border-b border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800">
            Upload New Document
          </h2>
          <button
            onClick={handleClose}
            disabled={uploadMutation.isPending}
            className="p-1 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          {errorMsg && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2">
              <AlertTriangle size={14} className="text-red-500 mt-0.5 shrink-0" />
              <p className="text-sm text-red-700">{errorMsg}</p>
            </div>
          )}

          {/* File Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Document File (PDF/XLSX) <span className="text-red-700">*</span>
            </label>
            <label className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 border-dashed rounded-xl hover:border-blue-500 bg-gray-50 cursor-pointer group">
              <div className="space-y-2 text-center">
                <FileText className="mx-auto h-12 w-12 text-gray-400 group-hover:text-blue-500" />
                <div className="text-sm text-gray-600">
                  <span className="font-medium text-gray-600 group-hover:text-blue-500">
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
                <p className="text-xs text-gray-500">
                  {file ? (
                    <span className="font-semibold text-blue-600">{file.name}</span>
                  ) : (
                    "Max file size: 10MB. Supported formats: PDF, XLSX."
                  )}
                </p>
              </div>
            </label>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Name / Title <span className="text-red-700">*</span>
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => { setName(e.target.value); clearError(); }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                placeholder="e.g: Panduan Akademik"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Version <span className="text-red-700">*</span>
              </label>
              <input
                type="text"
                required
                value={version}
                onChange={(e) => { setVersion(e.target.value); clearError(); }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                placeholder="e.g: v1, v2"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Year (Optional)
              </label>
              <input
                type="number"
                value={year}
                onChange={(e) => { setYear(e.target.value); clearError(); }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none"
                placeholder="e.g: 2024"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Category (Optional)
              </label>
              <input
                type="text"
                value={category}
                onChange={(e) => { setCategory(e.target.value); clearError(); }}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none"
                placeholder="e.g: Akademik"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Replaces Document (Optional)
            </label>
            <select
              value={replacesId ?? ""}
              onChange={(e) => { setReplacesId(e.target.value || null); clearError(); }}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none"
            >
              <option value="">New Document</option>
              {activeDocs.map((doc) => (
                <option key={doc.id} value={doc.id}>
                  {doc.name} ({doc.version ?? "-"}{doc.year ? `, ${doc.year}` : ""})
                </option>
              ))}
            </select>
            {replacesDoc && (
              <div className="mt-2 flex items-start gap-2 p-2.5 bg-amber-50 border border-amber-200 rounded-lg">
                <AlertTriangle size={14} className="text-amber-500 mt-0.5 shrink-0" />
                <p className="text-xs text-amber-700">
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
                className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-xl hover:bg-gray-200 font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={uploadMutation.isPending || !file}
                className="flex-1 px-4 py-2 text-white rounded-xl font-medium transition-colors disabled:opacity-50 flex justify-center items-center gap-2"
                style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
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
              <p className="text-xs text-center text-gray-400">
                Please wait, indexing in progress...
              </p>
            )}
          </div>
        </form>
      </div>
    </div>
  );
};
