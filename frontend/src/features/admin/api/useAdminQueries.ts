import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adminApi } from "./adminApi";

// Query keys for cache management
export const adminKeys = {
  documents: ['admin', 'documents'] as const,
  indexingJob: (id: number) => ['admin', 'indexingJob', id] as const,
  indexingJobs: ['admin', 'indexingJobs'] as const,
  auditLogs: ['admin', 'auditLogs'] as const,
  users: ['admin', 'users'] as const,
};

/* --- Document Management Hooks --- */

// Hook for fetching documents list
export const useDocuments = (skip = 0, limit = 100) => {
  return useQuery({
    queryKey: [...adminKeys.documents, skip, limit],
    queryFn: () => adminApi.getDocuments(skip, limit),
  });
};

// Hook for Upload Document
export const useUploadDocument = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (formData: FormData) => adminApi.uploadDocument(formData),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.documents });
      queryClient.invalidateQueries({ queryKey: adminKeys.indexingJobs });
    },
  });
};

// Hook for Delete Document
export const useDeleteDocument = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => adminApi.deleteDocument(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.documents });
    },
  });
};

// Hook for Update Document
export const useUpdateDocument = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, metadata }: { id: string, metadata: { version?: string; year?: number; category?: string; status?: string } }) => 
      adminApi.updateDocumentMetadata(id, metadata),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.documents });
    },
  });
};

/*  --- Indexing Job Hooks --- */

// Hook for polling indexing job status
export const useIndexingJobPolling = (jobId: number | null) => {
  return useQuery({
    queryKey: adminKeys.indexingJob(jobId!),
    queryFn: () => adminApi.getIndexingJob(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return 3000;
      if (data.status === "done" || data.status === "failed") {
        return false;
      }
      return 3000;
    },
  });
};

// Hook for fetching list of indexing jobs
export const useIndexingJobs = (skip = 0, limit = 50) => {
  return useQuery({
    queryKey: [...adminKeys.indexingJobs, "all", skip, limit],
    queryFn: () => adminApi.getIndexingJobs(skip, limit),
    refetchInterval: 3000,
  });
};

/* --- Audit Log Hooks --- */

export const useAuditLogs = (skip = 0, limit = 100) => {
  return useQuery({
    queryKey: [...adminKeys.auditLogs, skip, limit],
    queryFn: () => adminApi.getAuditLogs(skip, limit),
  });
};


/* --- Super Admin Hooks --- */
// Hook for fetching list of users
export const useUsers = (skip = 0, limit = 100) => {
  return useQuery({
    queryKey: [...adminKeys.users, skip, limit],
    queryFn: () => adminApi.getUsers(skip, limit),
  });
};

// Hook for updating user role (promote/demote admin)
export const useUpdateUserRole = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ identityNumber, action }: { identityNumber: string; action: 'promote' | 'demote' }) => 
      adminApi.updateUserRole(identityNumber, action),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.users });
    },
  });
};