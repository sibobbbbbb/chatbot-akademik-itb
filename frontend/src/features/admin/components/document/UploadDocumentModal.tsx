import { useState } from "react";
import { X, Upload, FileText } from "lucide-react";
import { useUploadDocument } from "../../api/useAdminQueries";
import { type AccessLevel } from "../../types";
import { APP_COLORS } from "@/utils/constants";

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const UploadDocumentModal = ({ isOpen, onClose }: UploadModalProps) => {
  const uploadMutation = useUploadDocument();

  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [version, setVersion] = useState("");
  const [year, setYear] = useState<string>("");
  const [category, setCategory] = useState("");
  const [accessLevel, setAccessLevel] = useState<AccessLevel>("public");

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !name || !version) return;

    const formData = new FormData();
    formData.append("file", file);
    formData.append("name", name);
    formData.append("version", version);
    formData.append("access_level", accessLevel);

    if (year) formData.append("year", year);
    if (category) formData.append("category", category);

    uploadMutation.mutate(formData, {
      onSuccess: () => {
        setFile(null);
        setName("");
        setVersion("");
        setYear("");
        setCategory("");
        onClose();
      },
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-white rounded-2xl w-full max-w-md overflow-hidden shadow-xl animate-in fade-in zoom-in-95 duration-200">
        <div className="flex items-center justify-between p-4 border-b border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800">
            Upload New Document
          </h2>
          <button
            onClick={onClose}
            className="p-1 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 space-y-4">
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
                    onChange={(e) => setFile(e.target.files?.[0] || null)}
                    required
                  />
                </div>

                <p className="text-xs text-gray-500">
                  {file ? (
                    <span className="font-semibold text-blue-600">{file.name}</span>
                  ) : (
                    'Max file size: 10MB. Supported formats: PDF, XLSX.'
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
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                placeholder="e.g: Academic Guidelines"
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
                onChange={(e) => setVersion(e.target.value)}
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
                onChange={(e) => setYear(e.target.value)}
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
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none"
                placeholder="e.g: Academic"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Access Level <span className="text-red-700">*</span>
            </label>
            <select
              value={accessLevel}
              onChange={(e) => setAccessLevel(e.target.value as AccessLevel)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg outline-none"
            >
              <option value="public">Public (All Students)</option>
              <option value="dosen">Lecturer</option>
              <option value="admin">Admin Only</option>
            </select>
          </div>

          <div className="pt-4 flex gap-3">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-xl hover:bg-gray-200 font-medium transition-colors"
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
                <span className="loading loading-spinner loading-sm"></span>
              ) : (
                <Upload size={18} />
              )}
              {uploadMutation.isPending ? "Uploading..." : "Upload & Index"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
