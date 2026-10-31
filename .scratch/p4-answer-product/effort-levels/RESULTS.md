# Đo 4 mức thinking của DeepSeek V4.1 Flash — 31/10/2026

Câu hỏi thí nghiệm: nên cố định `reasoning.effort` ở mức nào, và có nên phân tầng (tắt / vừa / tối đa) thay vì cố
định? Kèm kiểm luôn `LLM_ANALYZER_EFFORT` và `LLM_GENERATOR_EFFORT` có nên khác nhau.

## Thiết kế

| Hạng mục | Giá trị |
|---|---|
| Model | `deepseek/deepseek-v4.1-flash-1017` |
| Provider | ghim `deepinfra` (`--pin-provider deepinfra`, `allow_fallbacks: false`) |
| Bộ câu | `docs/gold/devset-v1.jsonl`, 30 câu đầu, chế độ `g1` |
| Bản corpus | `2026-10-08@bfc575b04422` · biến thể `b2s1s3a` · config `0f505b39d692ef31` |
| Prompt | cặp zero-shot đóng băng (analyzer `00cfdcda…`, generator `69714aa6…`) — như A/B few-shot |
| Biến độc lập | `LLM_ANALYZER_EFFORT` = `LLM_GENERATOR_EFFORT` ∈ {`none`, `low`, `high`, `max`}; một lượt thêm `analyzer=none, generator=low` |
| Ngày chạy | 31/10/2026, bộ truy hồi thật (Qdrant 3 190 điểm + PG 32 040 provision) |
| Chi phí | $0,12 cho 4 lượt × 30 câu + probe |

Lệnh (mỗi mức một lượt, cùng mọi thứ khác):

```bash
APP_PROFILE=benchmark LLM_ANALYZER_EFFORT=$e LLM_GENERATOR_EFFORT=$e \
  uv run python scripts/eval_answer.py --gold docs/gold/devset-v1.jsonl --limit 30 --modes g1 \
    --variant b2s1s3a --pin-provider deepinfra \
    --model deepseek/deepseek-v4.1-flash-1017 --out /tmp/eff-$e.json
```

## Kết quả (N=30, g1)

| mức | số đúng | ngoài chunk trích | cite P | cite R | từ chối | sinh lại | fb analyzer | `length` | p50 | p95 | $/câu | reasoning TB a/g |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `none` | 0/13 | 0,000 | 0,552 | 0,467 | 3,3 % | 0 | 0 % | 0 | 4,7 s | 9,1 s | 0,00050 | 0 / 0 |
| `low` | 2/13 | 0,000 | 0,524 | 0,567 | 6,7 % | 1 | 0 % | 0 | 12,4 s | 35,9 s | 0,00058 | 607 / 799 |
| `high` | 2/15 | 0,000 | 0,525 | 0,500 | 6,7 % | 0 | 0 % | 0 | 19,2 s | 40,8 s | 0,00095 | 614 / 956 |
| `max` | 1/10 | 0,000 | 0,593 | 0,533 | 3,3 % | 0 | 0 % | 0 | 45,7 s | 124,3 s | 0,00120 | 1 357 / 1 438 |
| `a=none, g=low` | 1/13 | 0,000 | 0,493 | 0,533 | 3,3 % | 1 | 0 % | 0 | 11,3 s | 28,3 s | 0,00042 | 0 / 799 |

So cặp với `low` (paired bootstrap 2 000 mẫu, resample câu): chênh lệch **số đúng = +0,0000 ở cả ba mức** (p=1,000,
N ghép cặp 5–6 câu); chênh cite P đều nằm trong khoảng tin cậy 95 % (`none` −0,006 p=0,93; `high` −0,013 p=0,75;
`a=none, g=low` −0,018 p=0,23).

## Phát hiện

1. **Không mức nào thắng `low`.** `high` và `max` đắt hơn, chậm hơn, không hơn metric nào. `max` đổi trạng thái
   5/30 câu so với `low` nhưng cite P bằng đúng `low` trên phần ghép cặp ⇒ thay đổi hành vi, không phải cải thiện.
   p95 `max` = 124 s, phá mục tiêu demo 3–5 user đồng thời.
2. **`none` hỏng âm thầm, và bộ metric hiện tại che mất.** qid 15 ("Nội dung Khoản 21 Điều 32 NĐ 168/2024"):
   `none` trả đúng chuỗi cố định `Kết luận: không tìm thấy căn cứ` (31 ký tự) trong khi bằng chứng **có** chunk liên
   quan một phần; `low` và `max` trả lời được (576 / 425 ký tự, đúng nội dung điểm c khoản 21 + 04 điểm trừ GPLX).
   Chuỗi này do prompt quy định (`generator_prompt.deepseek-v4.1-flash-1017.md`, hàng "không chunk nào liên quan")
   nên lượt đó có `status="answer"` ⇒ **không** vào `từ chối`, và bị loại khỏi `cite P` (câu không trích dẫn)
   ⇒ chỉ hiện một phần ở `cite R` (0,467 so với 0,567). Đây là lỗ hổng đo, không phải lỗi của model.
3. **Tiền không nằm ở thinking, nằm ở prompt Bằng chứng.** `none` chỉ rẻ hơn `low` 14 % dù thinking về 0, vì
   ~4 000 token Bằng chứng chiếm gần hết chi phí. "Tắt thinking để tiết kiệm" là lý do sai; đòn tiền là số chunk.
   Đòn **độ trễ** thì thinking thật: p50 4,7 s so với 12,4 s.
4. **Tách vai không đáng.** `analyzer=none, generator=low` rẻ hơn 28 % và p95 thấp hơn 21 %, cùng số câu bỏ cuộc /
   sinh lại / fallback, nhưng qid 2 bị analyzer xếp `ngoai_pham_vi` ⇒ **từ chối một câu hợp lệ** (qid 2 cũng là câu
   đổi trạng thái duy nhất ở A/B few-shot ⇒ câu biên thật). Tiết kiệm $0,00016/câu không đổi được lấy rủi ro
   từ chối oan.

## Ghi chú kỹ thuật (đo trực tiếp, không suy từ docs)

- OpenRouter chỉ nhận **enum** `max|xhigh|high|medium|low|minimal|none`; gửi số (`"100"`, `"0"`) ⇒ HTTP 400
  `reasoning.effort: Invalid option`. Ghi chú "budget 1–100, `low`=50" là mapping nội bộ của DeepSeek, không điều
  khiển được qua OpenRouter.
- **Để trống `LLM_*_EFFORT` = thinking mặc định của provider**, không phải tắt: probe 1 câu không gửi `reasoning`
  cho `reasoning_tokens` ăn hết trần 1 024. `.env.example` ghi "Trống = không gửi" dễ đọc thành "trống là rẻ" —
  thực tế ngược lại.
- **`minimal` không nằm dưới `low`**: probe 1 câu (trần 8 192) cho `minimal` 3 395 token thinking so với `low` 794
  (`medium` 2 222, `high` 2 489, `xhigh` 2 455, `max` 7 448). Đừng giả định thứ tự alias; chỉ `none` là chắc chắn
  0 và `low` là mức thấp nhất còn thinking.
- Ghim `deepinfra` hoạt động với cả 7 giá trị effort (response trả `provider: DeepInfra`).

## Kết luận

**Cố định `low` cho cả hai vai, không phân tầng.** Lý do: (a) không mức nào tốt hơn; (b) `none` nhanh 4× nhưng chỉ
rẻ hơn 14 % và đổi lại là bỏ cuộc trên câu có bằng chứng một phần — đúng loại câu người dùng thật hay hỏi;
(c) `max` phá p95; (d) phân tầng theo độ khó cần một bộ phân loại mới và phá tính tái lập của gold (ADR-0009,
ADR-0022), trong khi lợi ích đo được bằng 0.

Điều kiện để mở lại: nếu sau này cần giảm p95, `none` cho analyzer là ứng viên duy nhất có số — nhưng phải đo trên
≥100 câu và đếm riêng số lượt trả đúng chuỗi `không tìm thấy căn cứ` khi `degraded=false` (xem ticket 06).

Output thô: `/tmp/eff-{none,low,high,max,anone}.json` (có thể mất sau reboot).
