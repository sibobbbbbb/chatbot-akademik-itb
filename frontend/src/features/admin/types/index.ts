// --- Document Sections ---
export type AccessLevel = 'public' | 'dosen' | 'admin';
export type DocumentStatus = 'INDEXING' | 'ACTIVE' | 'PENDING_SUPERSESSION' | 'SUPERSEDED' | 'FAILED';

export interface DocumentData {
  id: string;
  filename: string;
  name: string;
  version: string;
  year?: number | null;
  replaces_id?: string | null;
  category?: string | null;
  access_level: AccessLevel;
  status: DocumentStatus;
  description?: string | null;
  uploaded_by: number;
  uploaded_at: string;
  updated_at: string;
}
export interface UploadDocumentResponse {
  id: string;
  name: string;
  version: string;
  message: string;
}

// --- Indexing Job Sections ---
export type JobStatus = 'pending' | 'extracting' | 'chunking' | 'embedding' | 'storing' | 'done' | 'failed';

export interface IndexingJob {
  id: number;
  document_id: string;
  document_name: string;
  status: JobStatus;
  total_chunks: number;
  done_chunks: number;
  progress_pct: number;
  error_msg?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
  created_at: string;
}

// --- Audit Log Sections ---
export type AuditLogStatus = 'SUCCESS' | 'ERROR' | 'WARNING' | 'INFO';

export interface AuditLog {
  id: number;
  action: string;
  resource_action?: string | null;
  endpoint: string;
  user_identity: string;
  status: AuditLogStatus;
  details?: string | null;
  timestamp: string;
}

// --- Pagination Response ---
export interface PaginatedResponse<T> {
  data: T[];
  page: number;
  limit: number;
  total?: number;
}
