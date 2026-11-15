# 05: Arm A9 contextual — prompt đóng băng, cache, probe giá

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** Arch (gọi API, không cần GPU). Luật dừng đã đủ để tự chạy: vượt ước tính 20 % **hoặc** tổng dự kiến > $1,0 thì **dừng, báo chủ dự án**.

**What to build:** arm contextual: LLM **ghim đúng model của ADR-0033 §1** (`deepseek/deepseek-v4.1-flash-1017`, không đọc `LLM_MODEL` sống),
effort thấp, tối đa 96 token, 1 lần thử lại; viết 1–2 câu bồi cảnh cho mỗi chunk A0. **Tệp prompt commit cùng ticket**, hash ghi vào cache;
cache khoá theo `(chunk_id, prompt_hash)`; lỗi/timeout/rỗng ⇒ dùng text trần, đếm `ctx_failed`. Text dùng cho cả BM25 và dense = bồi cảnh +
text chunk. **Probe 100 chunk trước** để đo giá thật rồi mới chạy toàn bộ.

**Tiêu chí:**

- [ ] Tệp prompt + hash committed trước lượt chạy; cache ghi `model`, `prompt_hash`, ngày.
- [ ] Probe 100 chunk: ghi `usage.cost` thật + ngoại suy toàn bộ; nếu vượt ngưỡng thì dừng và ghi rõ trong Comments (không tự chạy tiếp).
- [ ] Artifact: sinh lại **từ cache** ra byte-identical; `ctx_failed` khớp số dòng dùng text trần; báo tỷ lệ lỗi cạnh bảng.
- [ ] Thiếu credit/khoá (401/402) ⇒ dừng báo chủ dự án, không retry vô hạn.
- [ ] Chạy toàn bộ ⇒ bảng dev hai ngân sách, mẫu số 255/334/237, `config_hash`, và câu "không tái lập từng bit" + đường dẫn cache.

## Comments
