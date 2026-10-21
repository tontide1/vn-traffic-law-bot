# 11: Trang "Văn bản pháp luật": danh sách văn bản của corpus

**What to build:** Trang chỉ đọc liệt kê văn bản trong corpus (số hiệu, tên, trạng thái hiệu lực) từ bảng `documents`; endpoint đọc tương ứng. Không có trang đọc toàn văn. **Cắt được**: khi cắt, nút header hiện "(SẮP CÓ)".

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (UI).

**Chạy trên:** Ubuntu (marker `pg`).

**Blocked by:** 07, 08

**Status:** done (21/10/2026, Ubuntu, PG thật + chạy UI thật bằng Playwright)

- [x] Số văn bản hiển thị khớp bảng `documents` của Bản corpus chốt (bằng chứng: `COUNT(*)` = 50 = số hàng API trả = số hàng bảng trên UI, Bản corpus `2026-10-08@bfc575b04422`)
- [x] Chạy thật, ảnh chụp vào Comments

## Comments

### 21/10/2026 — Làm trên Ubuntu

- Backend: `GET /api/documents` (router `api/documents.py`, công khai, không cần cookie; 503 khi không có PG). Truy vấn
  `db/queries.py::list_documents` đọc bảng `documents`: số hiệu, tên, trạng thái; không lọc `is_index`. Không trả
  `status_note` (ghi chú vận hành của việc dựng corpus, không phải câu chữ hiển thị).
- Tên: 12 văn bản có `title` = chuỗi rỗng (không phải NULL) nên truy vấn dùng `NULLIF(btrim(title), '')` rồi rơi về `label`.
  Phát hiện khi chạy UI thật: trước khi sửa, `100/2019/NĐ-CP` hiện tên trống.
- Frontend: nút header "Văn bản pháp luật" bỏ `disabled`/"(SẮP CÓ)", mở `DocumentsView` (view `documents` trong `App.tsx`,
  nút "Về trò chuyện"). `lib/documents.ts` ánh xạ `in-force` → "Còn hiệu lực", `in-force-amended` → "Còn hiệu lực, đã được
  sửa đổi, bổ sung", `repealed` → "Đã bị bãi bỏ". Giá trị lạ hiện nguyên mã (`superseded` chưa có trong dữ liệu, chưa có nhãn).
- Kiểm: `tests/test_documents.py` 1 test (guest không cookie → 200, số hàng = `COUNT(*)`, đủ 4 trường, không ai có tên rỗng)
  trên PG thật; `pytest tests/test_documents.py tests/test_api_sse.py` 15 passed (lần cuối, sau khi sửa tên rỗng); `ruff check .`
  sạch; `npm run build` (tsc + vite) sạch; `npm test` 12 passed. Test mới đỏ trước khi có endpoint (404).
- Chạy thật (Playwright, API thật trên DB dev với retriever giả, vite dev proxy): khách mở trang → 50 hàng, không tên rỗng,
  không tràn ngang trang ở 1280 và 412 px, không còn `data-soon` trên header, console chỉ có 401 của `/api/auth/me` (khách).
  Ảnh: `screenshots/p4-11/van-ban-desktop.png`, `screenshots/p4-11/van-ban-mobile.png`. Không tạo dữ liệu thử; tiến trình API
  và vite đã dừng.
- Lệch spec cần chủ dự án quyết: ADR-0023 cấm bộ đếm số văn bản trên frontend, nên trang KHÔNG hiện "50 văn bản". Tiêu chí
  "số văn bản hiển thị khớp" được kiểm bằng số hàng thay vì một con số trên màn hình.
- Chưa làm (ngoài phạm vi): trang đọc toàn văn (spec: không có); sắp xếp/lọc; ngày hiệu lực không hiển thị (spec chỉ yêu cầu
  số hiệu, tên, trạng thái).
