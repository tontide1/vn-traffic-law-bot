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

## Cách đọc

- Đây là **một model chấm một model**: chưa có số đồng thuận của người chấm chéo (ticket `07b`), nên chưa được gọi là "đã đo faithfulness" theo A9.
- Mẫu 20 câu cho `07b`: `cham-tay-20.md` (không có nhãn judge) + `cham-tay-20-nhan-judge.json` (nhãn judge, để tính đồng thuận sau khi chấm xong); seed `20261117`.
- Câu không có mệnh đề pháp lý (Từ chối/xã giao) nằm ngoài ba mức, không tính vào mẫu số.
- Ghi chú hiệu lực có trong đầu vào judge: 12/95 câu đã trả lời (xem ticket `07a` §Comments: `12` câu phải sinh lại sau khi phát hiện harness bỏ sót phần Bằng chứng này).

## Chạy lại

```bash
OPENROUTER_API_KEY=$(docker exec vn-traffic-law-bot-api-1 printenv OPENROUTER_API_KEY) \
  uv run python scripts/eval_faithfulness.py all --register 2 \
  --out-dir /home/tontide1/coding/vn-traffic-law-bot/artifacts/p10-07a
```
