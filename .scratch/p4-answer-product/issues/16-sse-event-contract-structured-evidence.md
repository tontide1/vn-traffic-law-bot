# 16: Hợp đồng sự kiện SSE + Bằng chứng có cấu trúc + quy ước lỗi/huỷ

**What to build:** chốt hợp đồng giữa API (ticket 07) và frontend (ticket 08) **trước khi** làm 08.

1. **Hợp đồng sự kiện SSE** thành bảng trong [spec](../spec.md) (mục "API và SSE"): mỗi sự kiện → các khoá payload + kiểu;
   tập trạng thái kết thúc (`answer`/`answer_warning`/`refusal`/`xa_giao`/`error`/`budget`) và mã `reason`
   (`vuot_tran_do_dai`, `het_ngan_sach`, …); `done` luôn mang `trace_id`. Một test owner khoá đúng tập khoá payload của
   từng sự kiện: đổi hợp đồng mà không sửa spec + test ⇒ đỏ.
2. **Bằng chứng có cấu trúc** trong sự kiện `evidence`: mỗi chunk ngoài `n`/`chunk_id`/`dia_chi`/`noi_dung` thêm
   `doc_id`, số hiệu + loại văn bản (`documents.jsonl`: `number`, `kind`, `label`), địa chỉ tách trường (Điều/Khoản/Điểm từ
   `provision_id`, dùng lại logic của `answer/display.py`, không viết parser thứ hai), trạng thái hiệu lực của provision
   (`EvidenceChunk.status`), ngày hiệu lực văn bản (`documents.jsonl`: `effective`) và **Ghi chú hiệu lực gắn theo chunk**
   (`Evidence.notes` có `provision_id`; hiện đang gửi danh sách phẳng `ghi_chu`). Thiếu dữ liệu thì để `null`, không bịa.
   Lý do: spec dòng 132 yêu cầu UI hiển thị "ngày hiệu lực văn bản, Ghi chú hiệu lực ngay dưới trích dẫn tương ứng".
3. **Sự kiện `error` không lộ chi tiết nội bộ:** client nhận thông báo chung (+ `reason` nếu có: `timeout`, `loi_truy_hoi`,
   `loi_sinh`); chuỗi exception chỉ nằm trong trace. Hiện `turn.py`/`api/app.py` gửi `f"{type(exc).__name__}: {exc}"`.
4. **Quy ước lỗi và huỷ** ghi vào spec (bảng): timeout → `error` + `done`, trace `error`; client ngắt → lượt **chạy tiếp tới
   hết** để ghi trace + cộng chi phí (giới hạn bởi trần ngân sách + hạn mức IP); lỗi truy hồi → `error`; lỗi sinh lần 1 →
   `error`; lỗi sinh lại → bản nháp 1 `answer_warning`, hoặc Từ chối nếu trượt cổng lớp 3 (ADR-0025).

Không đổi: thứ tự sự kiện, quyết định "câu chữ Từ chối do UI render" (`text=""`), trace (`traces.detail`).

**Đọc trước:** [spec](../spec.md) (API và SSE, UI), ticket 07 + 08, `answer/turn.py`, `answer/display.py`,
`retrieval/retriever.py` (`EvidenceChunk`, `Evidence.notes`), `docs/corpus/artifacts/documents.jsonl`, ADR-0023, ADR-0025.

**Chạy trên:** Ubuntu (LLM giả, artifact thật với `sources={}`).

**Blocked by:** 07 (code trên nhánh `p4-07-api`, chưa merge)

**Status:** done

- [x] Bảng hợp đồng sự kiện trong spec + test owner khoá tập khoá payload từng sự kiện (`tests/test_api_sse.py::test_hop_dong_su_kien_sse_khoa_khoa_payload`)
- [x] `evidence` có đủ trường cấu trúc ở mục 2; test trên artifact thật: một chunk của văn bản có `effective` ⇒ có ngày; chunk có Ghi chú hiệu lực ⇒ ghi chú nằm ở đúng chunk đó (`tests/test_api_sse.py::test_evidence_bang_chung_co_cau_truc_tren_artifact_that`, `tests/test_answer_display.py::test_split_provision`, `test_doc_metadata_co_du_truong_tu_artifact`)
- [x] `error` gửi client không chứa tên exception / chuỗi lỗi gốc; trace vẫn giữ chi tiết (`tests/test_api_sse.py::test_error_khong_lo_chi_tiet_noi_bo_va_trace_giu_nguyen`, `tests/test_api_sse.py::test_timeout_ghi_trace_error_va_done_kem_trace_id`)
- [x] Bảng quy ước lỗi/huỷ trong spec (mục "API và SSE" trong `spec.md`)
- [x] Ticket 08 cập nhật "Đọc trước" trỏ tới bảng hợp đồng (`.scratch/p4-answer-product/issues/08-frontend-chat.md`)
- [x] `uv run ruff check` sạch; test có mục tiêu xanh (ghi output nguyên văn)

## Comments

### 16/10/2026 — Triển khai hoàn tất bởi agent

1. **Hợp đồng sự kiện SSE & Quy ước lỗi/huỷ:** Đã thêm 2 bảng chi tiết vào `spec.md` (mục "API và SSE"). Test owner `test_hop_dong_su_kien_sse_khoa_khoa_payload` khoá chặt tập khoá payload của 9 sự kiện (`analyzing`, `retrieving`, `evidence`, `generating`, `checking`, `answer`, `refusal`, `error`, `done`) và 14 trường của từng chunk trong `evidence`.
2. **Bằng chứng có cấu trúc:** `display.py` dùng chung hàm tách `_parse_provision()` cho cả `split_provision()` và `natural_address()` (bỏ hoàn toàn parser thứ hai). `turn.py` gán đầy đủ 14 trường chunk: `doc_id`, `so_hieu`, `loai_van_ban`, `nhan`, `dieu`, `khoan`, `diem`, `hieu_luc`, `ngay_hieu_luc` và `ghi_chu` (lọc từ `evidence.notes` theo `provision_id`). Thiếu trường để `null`, không bịa.
3. **Khử lộ lỗi nội bộ:** `turn.py` và `api/app.py` không còn gửi exception class/chuỗi lỗi gốc ra client; client chỉ nhận `SAMPLE_LOI` và `reason` (`"timeout"`, `"loi_truy_hoi"`, `"loi_sinh"`, `"loi_he_thong"`). Chi tiết lỗi và exception traceback vẫn được lưu trọn vẹn trong `traces.detail["error"]`.
4. **Đổi tên trường theo review kiến trúc sư & chủ dự án chốt:** `number` → `so_hieu`, `kind` → `loai_van_ban`, `label` → `nhan`, `status` → `hieu_luc`, `effective` → `ngay_hieu_luc` đồng bộ trên `turn.py`, `spec.md` và `tests/test_api_sse.py`.
5. **Cập nhật Ticket 08:** Mục "Đọc trước" đã cập nhật trỏ tới Bảng hợp đồng sự kiện SSE và Bảng quy ước lỗi/huỷ trong `spec.md`.

**Output ruff check:**
```
$ uv run ruff check src tests
All checks passed!
```

**Output pytest có mục tiêu:**
```
$ uv run --extra dev pytest -q tests/test_answer_display.py tests/test_answer_turn.py tests/test_citation_check.py tests/test_analyzer.py tests/test_generator.py tests/test_api_sse.py
........................................................................ [ 62%]
...........................................                              [100%]
115 passed in 79.19s (0:01:19)
```
