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
