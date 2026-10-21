# 17: S1 nhận địa chỉ viết "Điều → khoản → điểm" + viết tắt "NĐ/TT"; sửa câu gợi ý trang chủ

Mở từ phát hiện 2 + 3 khi chạy thật ticket 08 (Comments 21/10 của [08](08-frontend-chat.md), HANDOFF 21/10 §1).

**Nguyên nhân gốc (kiểm 21/10, Ubuntu, `AddressIndex.from_artifact(docs/corpus/artifacts)`):**

1. **Thứ tự lớn → nhỏ.** `corpus.legal_address` chỉ ghép chuỗi theo thứ tự văn bản luật ("điểm c khoản 7 Điều 7").
   Người dùng hay viết "Điều 7 khoản 7 điểm c" ⇒ parser tách 3 mẩu rời; mẩu khoản/điểm không có Điều nên `emit` bỏ,
   S1 chỉ còn ứng viên `…:Điều7` ⇒ `_s1_branch_chunks` lấy top chunk của **cả Điều 7** theo BM25 ⇒ ra K6/K13 thay vì
   `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc`.
2. **Viết tắt "NĐ 168/2024", "TT 79/2024"** không được `_LOOSE_DOC_RE` nhận ⇒ không ra văn bản, `resolution =
   provision_khong_co` (sai: provision có trong corpus).
3. **Câu gợi ý "Nộp đủ hồ sơ thì mấy ngày có cà vẹt xe đi Campuchia?"** (`frontend/src/components/Home.tsx:8`, lấy
   từ `devset-v1-colloquial.jsonl:22`): gold là `58/VBHN-BXD…Điều59.Khoản7.Điểmc` — cấp **Giấy phép liên vận** VN–Campuchia
   (1 ngày làm việc), **không** phải cấp cà vẹt. Câu do LLM sinh trộn hai khái niệm ⇒ hệ trả "không tìm thấy căn cứ" về
   cà vẹt là đúng. HANDOFF ghi "thiếu TT 24/2023/TT-BCA" là sai: 24/2023 đã được 79/2024/TT-BCA thay, và 79/2024 có
   trong corpus qua 41/VBHN-BCA.

**What to build:**

- [x] `address_lookup`: chuẩn hoá chuỗi "Điều X [,] khoản Y [,] điểm Z" trong **câu hỏi** về thứ tự luật trước khi gọi
      `parse_legal_references` (không sửa parser chung của corpus — `cross_references`/`amendments` dùng nó trên văn bản luật).
- [x] `_LOOSE_DOC_RE` nhận `NĐ`/`TT` (có ranh giới từ).
- [x] Test owner ở `tests/test_address_lookup.py`: hai ca trên ra đúng Điểm, đỏ trước khi sửa.
- [x] Đổi câu gợi ý trang chủ thành câu hỏi đúng nội dung gold (Giấy phép liên vận).
- [ ] Chạy thật trên Arch (`b2s1s3a` + Qdrant): câu "Điều 7 khoản 7 điểm c Nghị định 168/2024…" ⇒ bằng chứng đầu là
      `Điều7.Khoản7.Điểmc`; câu gợi ý mới có trích dẫn.

**Không làm:** sửa nhãn câu 21–22 trong `devset-v1-colloquial.jsonl` (gold đúng provision, chỉ câu hỏi lệch — chủ dự án
quyết có viết lại câu hay không); đo lại bảng ablation.

**Chạy trên:** Ubuntu (hàm thuần + artifact thật); kiểm end-to-end trên Arch.

**Status:** ready-for-human (chờ chạy thật trên Arch)

## Comments

### 21/10/2026 — Sửa trên Ubuntu (chưa chạy thật)

- `retrieval/address_lookup.py`: `_small_first` đảo "Điều X[,] khoản Y[,] điểm Z" về thứ tự luật trước
  `parse_legal_references`; `_LOOSE_DOC_RE` nhận `NĐ`/`TT` (có `(?<!\w)`). Giới hạn đã biết: "điểm a, b" ở thứ tự lớn → nhỏ
  chỉ lấy `a` (như trước khi sửa).
- `tests/test_address_lookup.py::test_dia_chi_viet_tu_dieu_xuong_diem` (3 ca): **3 failed** trước sửa → pass sau sửa.
- Kiểm: `pytest -m "not integration"` trên address_lookup/answer_turn/jev_gate/retriever/api_sse/legal_address
  **182 passed**; `ruff check src tests` sạch; frontend `tsc --noEmit` sạch, `vitest run` 12 passed.
- `REQUEST_TIMEOUT_SECONDS` mặc định 60 → 180 s (`api/config.py`, `.env.example`, spec, PLAN P5 nginx) — phát hiện 1 của 08.
- Chưa tick ô cuối: cần Arch + Qdrant + proxy.
