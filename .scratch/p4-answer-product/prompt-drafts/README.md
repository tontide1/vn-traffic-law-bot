# Draft 6 tệp prompt theo model (ADR-0022) — chờ chủ dự án duyệt

**Trạng thái: DRAFT, chưa cài vào `src/`, chưa đóng băng mã băm.** Chép vào `src/traffic_law_chatbot/answer/`
là đổi hành vi của analyzer/generator ngay, nên bản nháp để ở đây cho tới khi chủ dự án duyệt từng tệp.

## Cài sau khi duyệt

```bash
cp .scratch/p4-answer-product/prompt-drafts/*_prompt.*.md src/traffic_law_chatbot/answer/
uv run ruff check .      # không đổi gì (chỉ tệp .md)
sha256sum src/traffic_law_chatbot/answer/*_prompt.*.md   # đối chiếu bảng dưới
```

`answer/prompts.py` chọn tệp theo `model.rsplit("/", 1)[-1]`, nên tên tệp phải khớp **đuôi slug OpenRouter**:

| Model chốt | Slug OpenRouter | Khoá tên tệp |
|---|---|---|
| DeepSeek V4.1 Flash (model chính, thinking `low`) | `deepseek/deepseek-v4.1-flash-1017` | `deepseek-v4.1-flash-1017` |
| Qwen3.7 Flash | `qwen/qwen3.7-flash` | `qwen3.7-flash` |
| Gemini 3.5 Flash-Lite | `google/gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` |

Slug kiểm bằng `GET https://openrouter.ai/api/v1/models` ngày 31/10/2026 (456 model): cả ba tồn tại và đều báo hỗ trợ
tham số `reasoning`. Riêng `qwen/qwen3.7-flash` **không** có `structured_outputs` ⇒ prompt analyzer của qwen siết
định dạng JSON bằng lời (không dựa vào schema).

## Thinking mức thấp

Chủ dự án chốt thinking `low` cho model chính. Code đọc biến môi trường, không hardcode (`answer/llm.py:161`), nên chỉ
cần đặt trong `.env` (không commit):

```
LLM_ANALYZER_EFFORT=low
LLM_GENERATOR_EFFORT=low
```

Đo bằng `scripts/eval_answer.py` cũng dùng đúng hai biến này ⇒ số gold ghi được "thinking low" nếu `.env` đặt trước khi chạy.
Để trống = không gửi `reasoning`, tức là model tự quyết (khác với `low`).

## Khác biệt giữa 3 cặp và căn cứ

Phần hợp đồng (schema JSON, `Kết luận:`/`Chi tiết:`, `[n]`, con số nguyên văn, ghi chú hiệu lực, `degraded`, sinh lại)
**giữ nguyên** ở cả 3 cặp — đó là ràng buộc code + ADR-0021/0024/0025, không phải chỗ để tinh chỉnh.

| Model | Tinh chỉnh trong draft | Căn cứ |
|---|---|---|
| DeepSeek (chính) | Thêm "trả lời ngay, không giải thích bước suy luận"; cấm cộng/tính tổng nhiều hành vi; ví dụ tách câu hỏi ghép rõ hơn | Thinking `low` ⇒ ít suy luận ngầm, các quy tắc phải viết tường minh |
| Gemini | Nhấn "không dùng kiến thức có sẵn, không nhắc NĐ 100/2019 hay văn bản ngoài `bang_chung`"; yêu cầu viết ngắn | P0-05 đo được gemini bịa "NĐ 168 không tồn tại" và trích NĐ 100/2019 (`.scratch/p0-bootstrap/issues/05-litellm-gemini.md`) |
| Qwen | Khoá ngôn ngữ (tiếng Việt, không trộn Anh/Trung), cấm ```json và markdown, tự kiểm "đủ 5 trường" trước khi xuất | OpenRouter không có `structured_outputs` cho model này ⇒ JSON phải ép bằng lời |

## Mã băm hiện tại (draft 31/10/2026)

```
b80ce1309a8af97bd9b5f7ab45f6130576a9d5e21c11fe4d17d84d1fa40e0e1e  analyzer_prompt.deepseek-v4.1-flash-1017.md
697a6e40552bd743c6eae06ef1c3190ceafb5ac4758ff9122ca51b662e8d8b81  generator_prompt.deepseek-v4.1-flash-1017.md
7b5e4872e6ec5cec5c46a30791181d9759c9cbb8f1693f6381d3ca5e776594fa  analyzer_prompt.qwen3.7-flash.md
837af4ae66d60bdd2eb7d10c5891bf67ce48623fcef3eb146e4dd6161c6d658c  generator_prompt.qwen3.7-flash.md
7d2071bbc772999482c99b587f1e7f0d6c5d9b3f7f73637e0e011096a07227d2  analyzer_prompt.gemini-3.5-flash-lite.md
03892f86a911fb251399cabd0077de4a530ffb53e55f33ecd53bc76849933c94  generator_prompt.gemini-3.5-flash-lite.md
```

Sửa một chữ ⇒ đổi mã băm ⇒ phải ghi lại bảng này **trước** lượt chạy gold (ADR-0022 đòi công bố prompt + mã băm).

## Chưa kiểm (phải ghi vào báo cáo nếu giữ nguyên)

- Chưa chạy model nào với 6 tệp này ⇒ các tinh chỉnh ở trên là **giả thuyết**, chưa có số dev chứng minh.
- Chưa kiểm citation P/R, độ đúng con số, tỷ lệ từ chối trên dev với prompt riêng; nếu giữ nguyên bản mặc định thì
  ba model dùng chung prompt (harness in cảnh báo).
- Layer 2 (prompt injection) đã có trong cả 6 tệp — cần trước khi đóng băng mã băm (ticket 12).
