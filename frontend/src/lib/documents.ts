// Trang "Văn bản pháp luật" (P4-11): chỉ đọc, công khai; backend không trả ghi chú vận hành.
import { call } from "./account";

export interface CorpusDocument { doc_id: string; so_hieu: string; ten: string; trang_thai: string }

// Nhãn theo máy đọc của bảng `documents` (corpus/registry.py STATUSES). Giá trị lạ hiện nguyên mã.
const TRANG_THAI: Record<string, string> = {
  "in-force": "Còn hiệu lực",
  "in-force-amended": "Còn hiệu lực, đã được sửa đổi, bổ sung",
  repealed: "Đã bị bãi bỏ",
  superseded: "Đã bị thay thế",
};

export const trangThaiLabel = (s: string) => TRANG_THAI[s] ?? s;

export const listDocuments = () => call<CorpusDocument[]>("GET", "/api/documents");

// `id`/`address` NULL với dòng không có địa chỉ pháp lý (preamble, phụ lục): hiển thị thì bỏ
// trống, không được coi là chuỗi.
export interface DocumentProvision { id: string | null; address: string | null; kind: string; text: string; status: string | null }
export interface DocumentDetail {
  document: { doc_id: string; so_hieu: string; ten: string; trang_thai: string | null; ngay_hieu_luc: string | null; ghi_chu: string | null };
  provisions: DocumentProvision[];
}
export interface LookupHit {
  doc_id: string; so_hieu: string | null; ten: string | null; dia_chi: string;
  dieu: string | null; khoan: string | null; diem: string | null;
  hieu_luc: string | null; snippet: string; score: number;
}

/** Toàn văn một văn bản; `doc_id` chứa dấu `/` nên phải mã hoá vào path. */
export const fetchDocument = (docId: string) =>
  call<DocumentDetail>("GET", `/api/documents/${encodeURIComponent(docId)}`);

/** Tra cứu điều/khoản theo từ khoá (BM25 của bộ truy hồi); `q` dưới 2 ký tự trả rỗng. */
export const searchDocuments = (q: string) =>
  call<LookupHit[]>("GET", `/api/documents/search?q=${encodeURIComponent(q)}`);
