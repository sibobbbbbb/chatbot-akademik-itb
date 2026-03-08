import { apiFetch } from "@/lib/api";
import type {
  DocumentData,
  IndexingJob,
  PaginatedResponse,
  UploadDocumentResponse,
  AuditLog,
} from "../types";
import { type UserProfile } from '@/features/auth/types';

export const adminApi = {

  /*
    --- Document Management API Endpoints ---
  */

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

  // Activate/deactivate document
  toggleDocument: async (
    documentId: string,
    activate: boolean,
  ): Promise<{ id: string; is_active: boolean; chromadb_synced: boolean }> => {
    const action = activate ? 'activate' : 'deactivate';
    return apiFetch(`/admin/documents/${documentId}/${action}`, {
      method: 'POST',
    });
  },

  /*
    --- Indexing Job API Endpoints ---
  */

  // Fetch indexing job status (NOTE: For now use polling system)
  getIndexingJob: async (jobId: number): Promise<IndexingJob> => {
    return apiFetch(`/admin/indexing/${jobId}`);
  },

  // Get list of indexing jobs (for admin dashboard)
  getIndexingJobs: async (
    skip = 0,
    limit = 50,
  ): Promise<PaginatedResponse<IndexingJob>> => {
    return apiFetch(`/admin/indexing?skip=${skip}&limit=${limit}`);
  },

  /*
    --- Audit Log API Endpoints ---
  */

  // Fetch audit logs
  getAuditLogs: async (
    skip = 0,
    limit = 100,
  ): Promise<PaginatedResponse<AuditLog>> => {
    return apiFetch(`/admin/audit-logs?skip=${skip}&limit=${limit}`);
  },

  /* 
    --- Super Admin API Endpoints ---
  */
  // Fetch list of users (for super admin management)
  getUsers: async (skip = 0, limit = 100): Promise<PaginatedResponse<UserProfile>> => {
    return apiFetch(`/admin/users?skip=${skip}&limit=${limit}`);
  },

  // Update user role (promote/demote)
  updateUserRole: async (identityNumber: string, action: 'promote' | 'demote'): Promise<{ status: string; message: string }> => {
    return apiFetch(`/admin/${action}/${identityNumber}`, {
      method: 'POST',
    });
  },
};
