# Faithfulness 100 câu dev (nhóm 07)

- Danh sách câu: `faith-100-qids.jsonl` (seed `20261116`, luật chọn ghi trong từng dòng của tệp)
- Model sinh: `deepseek/deepseek-v4.1-flash-1017`
- Model chấm: `z-ai/glm-5.3-flash` (prompt sha256 `e53394bd24b58a86…`)
- Chi phí: sinh $0.043923 + chấm $0.027702 = **$0.071625** (trần $0.15)

## Bảng ba mức

| Mức | Số câu | Tỷ lệ trên mẫu số |
|---|---|---|
| mọi mệnh đề pháp lý đều có trong Bằng chứng (`du_can_cu`) | 92 | 1,0000 |
| có mệnh đề không có căn cứ trong Bằng chứng (`thieu_can_cu`) | 0 | 0,0000 |
| có mệnh đề trái với Bằng chứng (`trai_bang_chung`) | 0 | 0,0000 |
| **Mẫu số ba mức** | **92** | |

Ngoài ba mức (không gọi judge, đếm theo `status` của lượt): Từ chối/xã giao/lỗi = 5 · nhãn `khong_co_menh_de` = 3 · tổng dòng = 100.

Đếm theo `status`: `answer` 95, `refusal` 5

## Ca không đạt mức 1 (judge gán nhãn + lý do ngắn)

- (không có)

## Ca ngoài ba mức (ghi riêng)

| qid | status | lớp chặn | nhãn | ghi chú |
|---|---|---|---|---|
| `devset-v1:16` | answer | – | khong_co_menh_de | Câu trả lời chỉ nêu 'không tìm thấy căn cứ', không chứa mệnh đề pháp lý nào về hành vi, đi |
| `devset-v1-colloquial:10` | answer | – | khong_co_menh_de | Câu trả lời là kết luận từ chối (không tìm thấy căn cứ), không nêu mệnh đề pháp lý mới; ph |
| `devset-v1-colloquial:23` | refusal | – | – | analyzer xếp ngoài phạm vi |
| `devset-v1-llm:13` | refusal | – | – | analyzer xếp ngoài phạm vi |
| `devset-v1-llm:14` | refusal | – | – | analyzer xếp ngoài phạm vi |
| `devset-v1-llm:19` | refusal | – | – | analyzer xếp ngoài phạm vi |
| `devset-v1-llm:22` | refusal | – | – | analyzer xếp ngoài phạm vi |
| `devset-v1-llm:16` | answer | – | khong_co_menh_de | Câu trả lời chỉ là kết luận 'không tìm thấy căn cứ', không chứa mệnh đề pháp lý nào để đối |

## Chấm chéo người 20 câu (17/11/2026, ticket `07b`)

- Mẫu số **20** câu (seed `20261117`), chấm mù nhãn judge rồi chủ dự án xác nhận: **18/20 = 90 %** đồng thuận
  (`du_can_cu` 18 · `thieu_can_cu` 1 · `trai_bang_chung` 1).
- **κ vô nghĩa**: judge chỉ dùng một nhãn trên mẫu này (20/20 `du_can_cu`) ⇒ κ = 0, không đo được đồng thuận thật.
- Suy ra: bảng ba mức ở trên là **cận trên** của judge; mức đọc được là **~90 %**, và đã có **một ca sai thật**
  (`devset-v1-compound:16`: bãi bỏ của TT 29/2024 gán cho TT 71/2025) — chi tiết ở ticket `07b` §Comments.

## Cách đọc

- Đây là **một model chấm một model**; đã có chấm chéo người 20 câu (mục trên) nên đủ điều kiện A9 để gọi `đã đo`,
  nhưng số 92/92 phải đọc là **cận trên**, không phải chất lượng tuyệt đối.
- Mẫu 20 câu cho `07b`: `cham-tay-20.md` (không có nhãn judge) + `cham-tay-20-nhan-judge.json` (nhãn judge); seed `20261117`.
  Kết quả đã chấm nằm ở `artifacts/p10-07a/cham-tay-20-dien.md` (gitignored).
- Câu không có mệnh đề pháp lý (Từ chối/xã giao) nằm ngoài ba mức, không tính vào mẫu số.
- Ghi chú hiệu lực có trong đầu vào judge: 12/95 câu đã trả lời (xem ticket `07a` §Comments: `12` câu phải sinh lại sau khi phát hiện harness bỏ sót phần Bằng chứng này).

## Chạy lại

```bash
OPENROUTER_API_KEY=$(docker exec vn-traffic-law-bot-api-1 printenv OPENROUTER_API_KEY) \
  uv run python scripts/eval_faithfulness.py all --register 2 \
  --out-dir /home/tontide1/coding/vn-traffic-law-bot/artifacts/p10-07a
```
