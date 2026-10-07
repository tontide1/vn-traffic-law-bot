# 12: Chunker đầy đủ và bộ bất biến chống chunk sai

**What to build:** Hoàn thiện chunker của ticket 10 trên **mọi văn bản HTML trong phạm vi** (ticket 11), theo ADR-0016, với bộ bất biến nghiệm thu mạnh (chủ dự án đặt nặng: chunk sai làm hỏng cả hệ thống RAG). Thêm vào lõi đã có:

- **Lá vượt trần** (chủ yếu Provision sửa đổi trích nguyên một Điều mới, nội dung trích dẫn là các node `content` phẳng không có cấu trúc con): tách theo ranh giới khoản được trích dẫn bên trong, rồi theo câu; ID chunk `provision~n`; `provision_id` của chunk vẫn là provision sửa đổi (ADR-0012, ADR-0013). Đã đo: gần như mọi lá vượt trần nằm ở văn bản sửa đổi (184/2025, 236/2026, 13/2025, 72/2025, 105/2026).
- **`annex_extracted`** (ADR-0015, chỉ node `auto_check: pass`) là chunk **riêng**, gắn id provision cha, có nhãn "bảng trích bằng model"; chunk của provision giữ bảng text layer nguyên văn. Việc xem ảnh và trích bảng **do model Muse Spark 1.3 Contributor xhigh làm** (ADR-0015); ticket này **không** viết code để trích hay sửa nội dung bảng.
- **Bảng** gắn đúng provision (nhờ ticket 09) đi theo chunk của provision chứa nó.
- **Footnote** VBHN ở metadata chunk, không vào chữ chunk; node `annex` thô không index.
- **Metadata** mỗi chunk: `provision_id`, `doc_id`, kind, số token, id Khoản cha, `part`, tiêu đề Chương/Mục.
- **Thống kê token** cho các văn bản HTML (trung vị, p90, p99, tỷ lệ chunk bị header chiếm hơn hai lần phần thân, số chunk tách) để so với số đo cũ trong ADR-0016.

Chunker độc lập với `relations.jsonl`: trạng thái bãi bỏ và phạm vi sửa đổi áp ở bước dựng index (ticket 18/19).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0016, ADR-0013, ADR-0015, `CONTEXT.md`.

**Blocked by:** 11.

**Status:** ready-for-agent

- [ ] Bộ bất biến chạy trên **mọi** văn bản HTML trong phạm vi và xanh: (a) không mất chữ, không lặp phần thân; (b) mọi con số pháp lý của provision có trong ít nhất một chunk của provision đó; (c) không chunk nào vượt `max_len` (1024); (d) không chunk chứa chuỗi footer vbpl; (e) ID chunk duy nhất; (f) `provision_id` của mọi chunk có trong `provisions.jsonl`
- [ ] Lá sửa đổi quá cỡ được tách theo khoản trích dẫn rồi theo câu, `provision~n`, và bất biến (a) vẫn đúng; kiểm trên ít nhất một lá quá cỡ có thật trong các văn bản `index=true` (sau bộ lọc ticket 11, 184/2025 chỉ còn Điều 27 và 72/2025 là `index=false`, nên ví dụ cũ "184/2025 Điều 20 Khoản 27" không còn trong corpus: chọn ca khác bằng cách đo lại) và 105/2026/TT-BCA Điều 2
- [ ] Chunk `Khoản#tail` chỉ sinh khi Khoản bị tách; đoạn kết của Khoản mang Lời dẫn của Khoản (kiểm trên 94/2026 Điều 19 Khoản 1 và các ca đã đo)
- [ ] `annex_extracted` có `auto_check: pass` thành chunk riêng gắn provision cha với nhãn rõ; node `needs-review` không index; chunk provision vẫn giữ bảng text layer nguyên văn
- [ ] Test snapshot trên file thật cho: Điều 6 Khoản 1 và Khoản 16 NĐ 168, một chỉ thị sửa đổi của 238/2026, một Khoản bị tách thành chunk Điểm (kiểm Lời dẫn được mang đủ), một chunk `#tail`
- [ ] Báo cáo thống kê token cho các văn bản HTML được ghi vào `## Comments` và so với ADR-0016 (nêu rõ chênh lệch nếu có); các đơn vị PDF chưa đo (ticket 17)
- [ ] Trần, header, việc có Chương/Mục là tham số cấu hình đã có sẵn; không thêm tham số mới ngoài các trục ablation đã nêu trong ADR-0016
- [ ] Review chéo: agent còn lại đọc diff của ticket này (và 09) trước khi đóng; tôi review bằng `/code-review`
- [ ] `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch; chạy nhẹ trên Ubuntu

## Comments
