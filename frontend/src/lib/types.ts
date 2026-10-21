// Kiểu payload theo "Bảng hợp đồng sự kiện SSE" (.scratch/p4-answer-product/spec.md, P4-16).

export interface Chunk {
  n: number;
  chunk_id: string;
  dia_chi: string;
  noi_dung: string;
  doc_id: string;
  so_hieu: string | null;
  loai_van_ban: string | null;
  nhan: string | null;
  dieu: string | null;
  khoan: string | null;
  diem: string | null;
  hieu_luc: string; // "con_hieu_luc" | "bi_sua_doi" | "bi_bai_bo" | ...
  ngay_hieu_luc: string | null; // ISO "2025-01-01"
  ghi_chu: string[];
}

/** Lỗi kiểm trích dẫn có vị trí (CitationError): start/end là chỉ số ký tự trong `text` của `answer`. */
export interface CheckError {
  kind: string; // trich_dan_ngoai_bang_chung | con_so_khong_trich_dan | con_so_khong_khop
  sentence: number;
  start: number;
  end: number;
  text: string;
}

export type AnswerStatus = "answer" | "answer_warning" | "xa_giao";
export type RefusalStatus = "refusal" | "budget";
export type DoneStatus = "answer" | "answer_warning" | "refusal" | "xa_giao" | "error" | "budget";

export type SseEvent =
  | { event: "analyzing"; data: Record<string, never> }
  | { event: "retrieving"; data: Record<string, never> }
  | { event: "evidence"; data: { chunks: Chunk[]; ghi_chu: string[]; degraded: boolean; degraded_reason: string | null } }
  | { event: "generating"; data: { lan: number; retry: boolean; loi: CheckError[] } }
  | { event: "checking"; data: { lan: number } }
  | { event: "answer"; data: { text: string; status: AnswerStatus; degraded: boolean; loi: CheckError[] } }
  | { event: "refusal"; data: { text: string; status: RefusalStatus; reason: string | null } }
  | { event: "error"; data: { message: string; reason: string | null } }
  | { event: "done"; data: { status: DoneStatus; trace_id: number | null; conversation_id?: number | null } };

export type SseEventName = SseEvent["event"];

/** Một lượt hỏi–đáp, dạng lưu ở localStorage (guest). */
export interface Turn {
  id: string;
  question: string;
  chunks: Chunk[];
  ghiChu: string[];
  degraded: boolean;
  text: string;
  status: DoneStatus | "pending";
  loi: CheckError[];
  refusalReason: string | null;
  errorReason: string | null;
  errorMessage: string | null;
  traceId: number | null;
  /** Bước đang chạy khi pending: analyzing → retrieving → evidence → generating → checking. */
  step: "analyzing" | "retrieving" | "evidence" | "generating" | "checking" | null;
  rating: 1 | -1 | null;
  /** Bước đang chạy khi gặp `error` (để hiện dấu ✕ đúng bước). */
  errStep: Turn["step"];
}

export interface Conversation {
  id: string;
  /** Tài khoản: id hội thoại trong PG (có sau `done` lượt đầu); guest: không có. */
  serverId?: number;
  title: string;
  updatedAt: number;
  turns: Turn[];
}
