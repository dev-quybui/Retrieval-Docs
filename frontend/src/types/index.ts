export type DocumentStatus = "uploaded" | "extracting" | "embedding" | "ready" | "error";

export interface DocumentItem {
  id: string;
  filename: string;
  status: DocumentStatus;
  error_message: string | null;
  chunk_count: number;
  metadata: Record<string, unknown>;
  uploaded_at: string;
}

export interface Citation {
  index: number;
  chunk_id: string;
  document_id: string;
  filename: string;
  page_number: number;
  section: string;
  score: number;
  content: string;
}

export interface Message {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  created_at: string;
}

export interface Session {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatRequest {
  session_id?: string | null;
  message: string;
  top_k?: number;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  documents: number;
  chunks: number;
  llm_provider: string;
}
