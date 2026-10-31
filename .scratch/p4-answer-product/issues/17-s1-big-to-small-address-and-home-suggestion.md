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

### 29/10/2026 — Chạy thật trên Arch (OpenRouter trực tiếp, Qdrant + PG thật)

Hạ tầng dựng lại từ đầu phiên này: PG 32 040 provision, Qdrant 3 190 điểm, `startup.verify` = `complete: true`
(ba nguồn cùng `2026-10-08@bfc575b04422`). Model `deepseek/deepseek-v4.1-flash-1017`, biến thể `b2s1s3a`, không Jev.

- **Câu địa chỉ — ĐẠT phần nội dung:** "Điều 7 khoản 7 điểm c Nghị định 168/2024 quy định xử phạt gì?" → bằng chứng có
  `Điều 7 Khoản 7 — 168/2024/NĐ-CP` qua bước `s1`, câu trả lời trích `[3] Điều 7 Khoản 7` (4.000.000–6.000.000 đồng) +
  `[4] Điều 7 Khoản 13` (trừ 4 điểm GPLX), 0 lỗi kiểm. Lỗi "trích Khoản 13 thay vì khoản 7" (21/10, phát hiện 3 ticket 08)
  **không tái hiện**.
- **Không đạt đúng chữ:** bằng chứng này ở **hạng 3** (hạng 1–2 là `Điều 19 Khoản 14 — 238/2026`, `Điều 48 Khoản 1 Điểm a
  — 168/2024`), không phải "bằng chứng đầu" như ô kiểm. Chủ dự án quyết: chấp nhận hạng 3 để tick, hay mở việc xếp hạng S1.
- **Câu gợi ý mới KHÔNG đạt:** "Nộp đủ hồ sơ thì mấy ngày được cấp giấy phép liên vận cho xe đi Campuchia?" (Home.tsx) →
  "Chưa tìm thấy căn cứ … **đang có hiệu lực**; quy định trước đây là 01 ngày làm việc", trong khi `Điều 59 Khoản 7 —
  58/VBHN-BXD` **có** trong bằng chứng ⇒ vấn đề là lọc hiệu lực (S3a), không phải S1.

**Phát hiện mới — truy hồi trượt với câu diễn đạt tự nhiên (đúng loại RQ1 đo):**

| Câu | Kết quả | Bằng chứng đầu |
|---|---|---|
| "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?" | "chưa có quy định mức phạt với xe máy" (không tìm thấy căn cứ) | `Điều 8 Khoản 6 Điểm b — 168/2024` (xe đạp), `Điều 19 Khoản 4/12 — 238/2026` |
| "Vượt đèn đỏ thì bị phạt thế nào?" (câu gợi ý #1 trang chủ) | "không tìm thấy căn cứ" | `Điều 19 Khoản 4 — 238/2026`, `Điều 6 Khoản 7 — 168/2024` (ô tô) |

Cùng một nguyên nhân: không có địa chỉ pháp lý, từ vựng "vượt đèn đỏ" không khớp "không chấp hành hiệu lệnh của đèn tín
hiệu giao thông", và `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc` (xe mô tô, 4–6 triệu) không lọt top 10. Ba câu gợi ý còn lại
(bấm còi, phạt nguội, giấy phép liên vận) thì trả lời có trích dẫn.

Đã thêm câu vào dev set: `docs/gold/devset-v1-bo-sung.jsonl` (gold `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc`), ghi ở
`docs/gold/devset-v1-report.md`. Chạy: `--gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-bo-sung.jsonl`.

### 31/10/2026 — chốt 4 câu gợi ý trang chủ (đo trên app thật, `APP_PROFILE=benchmark`, model trong `.env`)

Bật backend `uvicorn --factory traffic_law_chatbot.api:create_app` rồi gọi `POST /api/chat` (SSE) cho 8 câu ứng viên,
đọc sự kiện `evidence` + `answer`. Cả 8 lượt đều `status=answer`, 10 chunk bằng chứng, 0 từ chối.

| Câu | Kết quả | ms | Quyết |
|---|---|---|---|
| Vượt đèn đỏ thì bị phạt thế nào? | "Không tìm thấy căn cứ nêu mức phạt cụ thể đối với hành vi vượt đèn đỏ" | 117 988 | **bỏ** |
| Nộp đủ hồ sơ … giấy phép liên vận xe đi Campuchia? | đúng 01 ngày làm việc (Điểm c khoản 7 Điều 59 **NĐ 158/2024**, bản trước sửa đổi) + cảnh báo provision đã bị sửa đổi | 36 750 | bỏ khỏi trang chủ (nội dung đúng nhưng vướng hiệu lực, không hợp câu mồi) |
| Đi xe máy không đội mũ bảo hiểm bị phạt bao nhiêu? | 400 000–600 000 đồng | 19 436 | **thêm** |
| Đi trong khu dân cư mà cứ bấm còi liên tục có bị phạt không? | cấm dùng còi liên tục; ô tô 800 000–1 000 000 đồng | 26 218 | giữ |
| Bị camera ghi hình lỗi giao thông thì làm sao biết để nộp phạt nguội? | thông báo trong 10 ngày + tra Trang thông tin Cục CSGT | 71 753 | giữ |
| Bị phạt nguội thì có được xem lại hình ảnh vi phạm không? | có quyền đề nghị xem thông tin/hình ảnh | 25 831 | **thêm** |
| Cố ý làm hư hỏng đèn báo giao thông bị xử phạt thế nào? | 3–5 triệu cá nhân, 6–10 triệu tổ chức | 20 305 | dự phòng (không dùng) |
| Xe độ còi kêu to quá mức cho phép bị phạt thế nào? | "Chưa tìm thấy mức phạt riêng" | 32 687 | **không dùng** |

`frontend/src/components/Home.tsx`: thay 2 câu hỏng bằng 2 câu đã đo; 2 câu còn lại giữ nguyên.

Ghi chú độ trễ: p95 của 8 lượt ~72 s, một lượt 118 s vẫn dưới `REQUEST_TIMEOUT_SECONDS=180` nhưng sát trần — cần theo
dõi khi diễn tập demo (P5-01).
