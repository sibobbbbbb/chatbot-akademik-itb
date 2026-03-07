export type AccessLevel = 'public' | 'dosen' | 'admin';

export interface DocumentData {
  id: string;
  filename: string;
  name: string;
  version: string;
  year?: number | null;
  replaces_id?: string | null;
  category?: string | null;
  access_level: AccessLevel;
  is_active: boolean;
  description?: string | null;
  uploaded_by: number;
  uploaded_at: string;
  updated_at: string;
}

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

export interface PaginatedResponse<T> {
  data: T[];
  page: number;
  limit: number;
  total: number;
}

export interface UploadDocumentResponse {
  id: string;
  name: string;
  version: string;
  message: string;
}