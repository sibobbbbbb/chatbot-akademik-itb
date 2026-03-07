import { useState } from "react";
import {
  FileText,
  Plus,
  Trash2,
  CheckCircle2,
  XCircle,
  Loader2,
} from "lucide-react";
import { useDocuments, useDeleteDocument } from "../api/useAdminQueries";
import { UploadDocumentModal } from "./UploadDocumentModal";
import { APP_COLORS } from "@/utils/constants";

export const DocumentManagementView = () => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const { data: response, isLoading, isError } = useDocuments(0, 100);
  const deleteMutation = useDeleteDocument();

  const handleDelete = (id: string, name: string) => {
    const message = 
        `Delete document "${name}"?\n\n` +
        `This action is permanent and will remove the document from the AI knowledge base.`;

    if (window.confirm(message)) {
        deleteMutation.mutate(id);
    }
    };

  return (
    <div className="p-6 max-w-7xl mx-auto flex flex-col h-full overflow-hidden">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            RAG Document Management
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Manage the knowledge base for ITB Chatbot.
          </p>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white font-medium hover:shadow-md transition-all active:scale-[0.98]"
          style={{ backgroundColor: APP_COLORS.ITB_NAVY }}
        >
          <Plus size={18} />
          <span>Upload Document</span>
        </button>
      </div>

      {/* Table Area */}
      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm flex-1 overflow-hidden flex flex-col">
        <div className="overflow-x-auto flex-1">
          <table className="w-full text-left text-sm whitespace-nowrap">
            <thead className="bg-gray-50 text-gray-600 font-medium sticky top-0 z-10 border-b border-gray-200">
              <tr>
                <th className="py-3 px-4">Document Name</th>
                <th className="py-3 px-4">Version / Year</th>
                <th className="py-3 px-4">Access</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {isLoading && (
                <tr>
                  <td colSpan={5} className="py-12 text-center">
                    <Loader2 className="animate-spin h-8 w-8 text-blue-600 mx-auto" />
                    <p className="text-gray-500 mt-2">Loading documents...</p>
                  </td>
                </tr>
              )}

              {isError && (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-red-500">
                    Failed to load document data.
                  </td>
                </tr>
              )}

              {response?.data.map((doc) => (
                <tr
                  key={doc.id}
                  className="hover:bg-gray-50/50 transition-colors"
                >
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-blue-50 text-blue-600 rounded-lg">
                        <FileText size={16} />
                      </div>
                      <div>
                        <p className="font-medium text-gray-900">{doc.name}</p>
                        <p className="text-xs text-gray-500 max-w-50 truncate">
                          {doc.filename}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    <span className="inline-flex items-center px-2 py-1 rounded-md bg-gray-100 text-gray-700 text-xs font-medium">
                      {doc.version}
                    </span>
                    {doc.year && (
                      <span className="ml-2 text-gray-500">{doc.year}</span>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <span className="capitalize text-gray-700">
                      {doc.access_level}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    {doc.is_active ? (
                      <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-emerald-50 text-emerald-700 text-xs font-medium">
                        <CheckCircle2 size={14} /> Active
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-gray-100 text-gray-500 text-xs font-medium">
                        <XCircle size={14} /> Replaced
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => handleDelete(doc.id, doc.name)}
                      disabled={deleteMutation.isPending}
                      className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
                      title="Delete Document"
                    >
                      <Trash2 size={18} />
                    </button>
                  </td>
                </tr>
              ))}

              {response?.data.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-gray-500">
                    No documents uploaded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <UploadDocumentModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
      />
    </div>
  );
};
