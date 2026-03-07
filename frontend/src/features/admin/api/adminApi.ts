import { apiFetch } from "@/lib/api";
import {
  type DocumentData,
  type IndexingJob,
  type PaginatedResponse,
  type UploadDocumentResponse,
} from "../types";

export const adminApi = {
  // Fetch list of documents
  getDocuments: async (
    skip = 0,
    limit = 100,
  ): Promise<PaginatedResponse<DocumentData>> => {
    return apiFetch(`/admin/documents?skip=${skip}&limit=${limit}`);
  },

  // Upload new document
  uploadDocument: async (
    formData: FormData,
  ): Promise<UploadDocumentResponse> => {
    return apiFetch(`/admin/documents/upload`, {
      method: "POST",
      body: formData,
    });
  },

  // Delete document
  deleteDocument: async (documentId: string): Promise<{ message: string }> => {
    return apiFetch(`/admin/documents/${documentId}`, {
      method: "DELETE",
    });
  },

  // Fetch indexing job status (NOTE: For now use polling system)
  getIndexingJob: async (jobId: number): Promise<IndexingJob> => {
    return apiFetch(`/admin/indexing/${jobId}`);
  },

  // Get list of indexing jobs (for admin dashboard)
  getIndexingJobs: async (skip = 0, limit = 50): Promise<PaginatedResponse<IndexingJob>> => {
    return apiFetch(`/admin/indexing?skip=${skip}&limit=${limit}`);
  },
};
