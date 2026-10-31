# A/B prompt DeepSeek V4.1 Flash: có/không ví dụ mẫu (few-shot) — 31/10/2026

Câu hỏi thí nghiệm: thêm **ví dụ mẫu** vào cặp prompt analyzer + generator có làm câu trả lời tốt hơn
**zero-shot** không? Kèm kiểm luôn trần `MAX_TOKENS` có đủ cho thinking hay không.

## Thiết kế

| Hạng mục | Giá trị |
|---|---|
| Model | `deepseek/deepseek-v4.1-flash-1017` (model chính, chốt 31/10) |
| Thinking | `LLM_ANALYZER_EFFORT=low`, `LLM_GENERATOR_EFFORT=low` (alias `low` = ngân sách 50/100) |
| Provider | ghim `deepinfra` (`--pin-provider deepinfra`, `allow_fallbacks: false`) |
| Bộ câu | `docs/gold/devset-v1.jsonl`, 30 câu đầu, chế độ `g1` (kiểm trích dẫn + cổng lớp 3) |
| Bản corpus | `2026-10-08@bfc575b04422` · biến thể `b2s1s3a` · config `0f505b39d692ef31` |
| Biến độc lập duy nhất | khối "Ví dụ minh hoạ" trong 2 tệp prompt; mọi thứ khác giống hệt |
| Ngày chạy | 31/10/2026, bộ truy hồi thật (Qdrant 3190 điểm + PG 32 040 provision) |

| Nhánh | Analyzer | Generator | Prompt sha256 |
|---|---|---|---|
| **A — zero-shot** | 4 447 ký tự | 4 500 ký tự | analyzer `00cfdcda…`, generator `69714aa6…` |
| **B — few-shot** (A + 3 ví dụ analyzer, 2 ví dụ generator) | 5 404 ký tự | 5 239 ký tự | analyzer `25bad5d0…`, generator `8de82c5c…` |

Tệp nhánh B: `ab-few-shot/`; nhánh A: `prompt-drafts/`.

## Phát hiện phụ (quan trọng hơn kết quả A/B): trần `MAX_TOKENS` cũ làm cắt JSON

Lượt chạy đầu (N=20) dùng trần **analyzer 2 048 / generator 4 096** cho thấy analyzer **chạm trần** vì
thinking cũng tính vào trần:

| Nhánh | analyzer `finish_reason="length"` | reasoning_tokens đỉnh | analyzer fallback |
|---|---|---|---|
| A | 1/20 | 2 046 (đúng bằng trần) | 5 % |
| B | 2/20 | 2 048 (đúng bằng trần) | 10 % |

JSON bị cắt giữa chừng ⇒ `analyzer` trả fallback (`hoi_luat` + câu thô). Đã nâng cả hai vai lên **8 192**
(`src/traffic_law_chatbot/answer/llm.py:51`; trần không phải chi phí, chỉ là giới hạn) rồi chạy lại:

| | trước (2 048 / 4 096) | sau (8 192 / 8 192) |
|---|---|---|
| analyzer `length` | 1–2 / 20 | **0 / 30** cả hai nhánh |
| analyzer completion đỉnh | 2 048 (chạm trần) | 3 086 (A) / 2 430 (B) |
| analyzer fallback | 5 % / 10 % | **0 %** |
| generator completion đỉnh | 3 598 / 4 096 | 3 611 (A) / 2 897 (B) — vẫn `stop` |

⇒ Trần cũ **quá thấp cho analyzer** (thinking ~600 token trung bình, đỉnh ~3 000). 8 192 còn ~2,6× headroom.

## Kết quả A/B (N=30, trần mới)

| Metric | A — zero-shot | B — few-shot |
|---|---|---|
| Số câu trả lời / Từ chối | 29 / 1 | 28 / 2 |
| **con số đúng** (trên tổng số con số) | 0,077 (1/13) | 0,118 (2/17) |
| con số ngoài chunk được trích | 0,000 | 0,000 |
| citation P | 0,525 (n=26) | 0,520 (n=25) |
| citation R | 0,500 | 0,467 |
| sinh lại (bản nháp hỏng) | 0 | 0 |
| lớp 3 → Từ chối | 0 | 0 |
| analyzer fallback | 0 % | 0 % |
| p50 / p95 | 12,5 s / 32,7 s | 11,7 s / 33,7 s |
| chi phí / câu | $0,00066 | $0,00062 |
| completion token trung bình (analyzer / generator) | 719 / 1 031 | 740 / 936 |

So cặp theo từng câu: 30/30 câu so được, **1 câu khác trạng thái** (qid 2: A trả lời, B Từ chối).

## Kết luận

1. **Không có khác biệt có ý nghĩa giữa zero-shot và few-shot.** Chênh lệch nằm trong nhiễu: cite R thấp hơn
   0,033 ở B nhưng mẫu số con số chỉ 13–17 con số cho 30 câu; 1 câu khác trạng thái.
2. **Chọn zero-shot** cho bản chốt: prompt ngắn hơn ~20 % (ít token vào hơn mỗi lượt), không thua metric nào,
   và đúng tinh thần "mô tả bài toán + chốt định dạng đầu ra" mà tài liệu DeepSeek nhấn mạnh.
3. **Việc đáng làm thật là trần `MAX_TOKENS`**, không phải ví dụ mẫu: trần cũ 2 048 làm 5–10 % lượt phân tích bị
   cắt và rơi fallback, sửa xong về 0 %.
4. **Chưa đủ bằng chứng để tuyên bố few-shot tốt/xấu trên V4.1.** Muốn có số bảo vệ được thì cần ≥100 câu và
   tầng có nhiều con số (`devset-v1.SỐ`/`-bo-sung`), so cặp theo câu + paired bootstrap (harness đã hỗ trợ
   `--bootstrap`). Với 13–17 con số, một chênh lệch 3–5 điểm % là nhiễu.

## Câu dùng khi pitching

> "Trên 30 câu dev với DeepSeek V4.1 Flash (thinking mức thấp, ghim provider), thêm ví dụ mẫu vào prompt
> **không** cải thiện chất lượng: citation P 0,525 so với 0,520, citation R 0,500 so với 0,467, độ đúng con số
> 1/13 so với 2/17, khác biệt nằm trong nhiễu. Vì vậy bản chốt dùng prompt zero-shot, ngắn hơn ~20 %.
> Ngược lại, thí nghiệm này phát hiện trần `max_tokens` 2 048 cắt mất 5–10 % JSON của bộ phân tích (thinking
> tính vào trần), làm câu trả lời rơi về fallback; nâng lên 8 192 thì hết cắt (0/30)."

## Tái lập

```bash
cp .scratch/p4-answer-product/prompt-drafts/*_prompt.deepseek-v4.1-flash-1017.md src/traffic_law_chatbot/answer/
set -a; . ./.env; set +a
APP_PROFILE=benchmark LLM_ANALYZER_EFFORT=low LLM_GENERATOR_EFFORT=low \
uv run python scripts/eval_answer.py --gold docs/gold/devset-v1.jsonl --limit 30 --modes g1 \
  --model deepseek/deepseek-v4.1-flash-1017 --pin-provider deepinfra --bootstrap 200 --out /tmp/ab-A.json
# nhánh B: đổi đường dẫn cp sang .scratch/p4-answer-product/ab-few-shot/
```

Chi phí cả hai nhánh (kể cả lượt chạy đầu bị hạ cấp do Qdrant tạm tắt): ~$0,09.
