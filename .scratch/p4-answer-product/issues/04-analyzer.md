# 04: Analyzer + câu đưa vào truy hồi (addendum ADR-0004 14/10)

**What to build:** Một lần gọi LLM qua LiteLLM, trả JSON: ý định (`hoi_luat`/`xa_giao`/`ngoai_pham_vi`), câu viết lại độc lập, câu hỏi con, loại phương tiện, tên thường gọi; **không** có trường địa chỉ pháp lý. JSON kiểm schema phía code (không tin `json_object` của Gemini); sai schema hoặc lỗi gọi → `hoi_luat` + câu thô, ghi lý do. Dựng `Query`: đơn lượt → câu thô; có lịch sử → câu viết lại; câu ghép → các câu hỏi con; `raw` luôn là câu thô; cờ config "luôn dùng câu viết lại". Lịch sử ≤ 6 lượt; lịch sử guest là dữ liệu không tin cậy: cắt 6 lượt + trần ký tự mỗi lượt (env), chỉ vào prompt như dữ liệu.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, ADR-0004 (kể cả mọi addendum), spec (Analyzer), HANDOFF đầu tệp (Gemini `json_object`).

**Chạy trên:** Ubuntu (Gemini qua LiteLLM; KHÔNG đọc `.env`).

**Blocked by:** —

**Status:** done

- [x] Test với LLM giả ở biên LiteLLM: mảng thay object / thiếu trường → `hoi_luat` + câu thô; đơn lượt `parts` = câu thô; có lịch sử dùng câu viết lại; câu ghép ra nhiều phần; `Query.raw` luôn là câu thô
- [x] Lịch sử guest quá dài bị cắt đúng trần
- [x] Prompt nằm trong file, có mã băm
- [x] Chạy thật trên ~10 câu dev (có câu xã giao, ngoài phạm vi, nhiều lượt), dán output vào Comments
- [x] `ruff check` sạch

## Comments

### 14/10/2026 — claude (worker, Ubuntu)

**Code:** `src/traffic_law_chatbot/answer/analyzer.py` (`analyze()` async qua `litellm.acompletion`, `build_query()`, `trim_history()`, `Analysis`), prompt `answer/analyzer_prompt.md`, `PROMPT_SHA256 = 76db575c02964139de4736ce5a6bf7a79e6daa67d701558ff2e6c3ceac90a4d1`. Test: `tests/test_analyzer.py` (11 ca, LLM giả ở `litellm.acompletion`).

**Quyết định nhỏ (giả định):**
- `history` = các lượt `(câu hỏi, câu trả lời)` cũ → mới; giữ 6 lượt cuối, mỗi câu cắt theo `ANALYZER_HISTORY_MAX_CHARS` (mặc định 1000). Cắt áp cho mọi lịch sử (guest lẫn tài khoản). Biến này **chưa** có trong `.env.example` (tệp đang có thay đổi của chủ dự án, không đụng).
- Gửi `response_format=json_schema` (LiteLLM 1.104.0 chuyển thành `response_json_schema` cho Gemini) **và** vẫn kiểm schema phía code. `cau_viet_lai` rỗng coi là sai schema.
- `cau_hoi_con` có ≥ 2 phần mới coi là câu ghép (ưu tiên hơn câu viết lại); 1 phần → như câu đơn.
- Cờ "luôn dùng câu viết lại" = tham số `always_rewrite` của `analyze()` (harness truyền), không phải env.
- Bỏ `temperature`: LiteLLM cảnh báo tham số này sắp bị gỡ với Gemini 3+.
- `cost` = `litellm.completion_cost(resp)`, lỗi → `None` (ticket 05 ghi `cost_unknown`).

**Chạy thật** (`gemini/gemini-3.5-flash-lite`, 10 câu: 2 colloquial, 2 compound, 2 llm-addr đầu tệp `docs/gold/devset-v1-*.jsonl`, 1 xã giao, 1 ngoài phạm vi, 2 nhiều lượt):

| câu | lịch sử | ý định | parts |
|---|---|---|---|
| Vượt đèn đỏ thì bị phạt bao nhiêu tiền vậy em? | 0 | hoi_luat | câu thô |
| Vượt đèn đỏ bị phạt bao nhiêu tiền vậy bạn? | 0 | hoi_luat | câu thô |
| Theo Khoản 3 Điều 11 TT 13/2025/TT-BCA …; đồng thời, … Điều 8 TT 38/2024/TT-BGTVT (VBHN 74/2026…) là gì? | 0 | hoi_luat | 2 câu hỏi con, giữ nguyên số hiệu |
| Nội dung Điểm a Khoản 4 Điều 8 NĐ 238/2026 …; ngoài ra, Điểm b Khoản 1 Điều 20 NĐ 94/2026 …? | 0 | hoi_luat | 2 câu hỏi con, giữ nguyên số hiệu |
| theo thông tư 105/2026 thì … áp dụng từ bao giờ? | 0 | hoi_luat | câu thô; tên thường gọi `thông tư 105/2026` |
| theo thông tư 12/2025/TT-BCA đổi bằng lái … ? | 0 | hoi_luat | câu thô; tên thường gọi `thông tư 12/2025/TT-BCA` |
| Chào bạn, cảm ơn nhé! | 0 | xa_giao | câu thô |
| Bạn là ai vậy? (thêm) | 0 | xa_giao | câu thô |
| Thủ tục ly hôn đơn phương cần giấy tờ gì? | 0 | ngoai_pham_vi | câu thô |
| Còn xe máy thì sao? (sau "Ô tô vượt đèn đỏ bị phạt bao nhiêu?") | 1 | hoi_luat | "Xe máy vượt đèn đỏ bị phạt bao nhiêu?" |
| Thế có bị trừ điểm bằng không? (sau "Đi xe máy không đội mũ bảo hiểm phạt bao nhiêu?") | 1 | hoi_luat | "Đi xe máy không đội mũ bảo hiểm có bị trừ điểm bằng lái xe không?" |

Fallback về `hoi_luat` vì sai schema: **0/10** lần chạy đầu. Lần chạy lại liền sau đó dính **429** (free tier 15 request/phút/model) ở câu xã giao ⇒ rơi đúng nhánh fallback `hoi_luat` + câu thô (`RateLimitError`), không ném lỗi; chạy lại sau 65 s ra `xa_giao`. Chi phí ~0,0004 USD/câu đơn, ~0,0008 USD/câu ghép. Lưu ý cho ticket 07: quota free tier 15 req/phút là trần thật khi demo (mỗi lượt hỏi luật tốn 2 request).

**Kiểm:** `uv run pytest -q tests/test_analyzer.py` → 11 passed; `uv run ruff check` + `ruff format --check` trên `answer/` và test → sạch.
