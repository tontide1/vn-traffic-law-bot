# Dev set v1

- Bản corpus: `2026-10-08@bfc575b04422`
- Seed: `20261009` (ghi trong mọi dòng; chạy lại cùng seed ra cùng file)
- Cách sinh: template cố định từ metadata (địa chỉ/nhãn/Chương-Mục), không gọi LLM — byte-tất định, không rò chữ provision
- Ngưỡng gần trùng (Jaccard trên token pháp lý): `0.8`
- Số câu: 89 L1=39, L2=31, L3=19
- Số đơn vị (doc_id) có câu: 27
- Tự trùng trong dev set: bỏ 11 câu
- Gần trùng gold set: bỏ 0 câu
- L3 neo gold vào provision NGUỒN (câu hỏi cần cả hai nhưng schema một gold).

## Chạy lại

```bash
uv run python scripts/make_devset.py --seed 20261009
```

## Bổ sung LLM

- Seed lấy mẫu: `20261010` (riêng với seed template)
- Model: `gemini/gemini-3.5-flash-lite` (temperature 0; ngày sinh trong file raw)
- Bản corpus: `2026-10-08@bfc575b04422`
- Lấy mẫu: 40 provision → sinh 40 câu, giữ 38
- Bỏ vi phạm địa chỉ (có số Điều/Khoản/Điểm): 1
- Bỏ gần trùng bộ template: 0
- Bỏ gần trùng gold set: 0
- Bỏ tự trùng trong bộ LLM: 1
- Số đơn vị (doc_id) có câu: 27
- Tier bộ này luôn `L2/llm` (prompt cấm địa chỉ provision; câu vi phạm đã bỏ chứ không giữ làm L1/llm).
- Tune dùng UNION (template + LLM) ở ngân sách bằng chứng cố định (ADR-0016); báo cáo thêm breakdown theo từng bộ con để phát hiện lệch.

## Bổ sung LLM có địa chỉ

- Seed lấy mẫu: `20261011` (riêng với seed template)
- Model: `gemini/gemini-3.5-flash-lite` (temperature 0; ngày sinh trong file raw)
- Bản corpus: `2026-10-08@bfc575b04422`
- Lấy mẫu: 15 provision → sinh 15 câu, giữ 14
- Bỏ câu thiếu địa chỉ: 1
- Bỏ gần trùng bộ template: 0
- Bỏ gần trùng gold set: 0
- Bỏ tự trùng trong bộ LLM: 0
- Số đơn vị (doc_id) có câu: 14
Tier theo địa chỉ: L1/llm-addr (số Điều/Khoản/Điểm), L2/llm-addr (chỉ số hiệu văn bản).
- Tune dùng UNION (template + LLM) ở ngân sách bằng chứng cố định (ADR-0016); báo cáo thêm breakdown theo từng bộ con để phát hiện lệch.

## Bổ sung câu ghép (L4/compound)

- Seed xáo cặp: `20261012` (riêng với seed template; chạy lại cùng seed ra cùng file)
- Bản corpus: `2026-10-08@bfc575b04422`
- Nguồn: `devset-v1.jsonl` (câu L1/L2) → 2406 cặp khác Điều (khác khoá văn bản+Điều; không dùng gold set để chọn cặp)
- Số câu: giữ 40 (tham số 40; gold mỗi câu là HỢP hai gold, cả hai bắt buộc)
- Bỏ tự trùng trong tầng: 1153
- Bỏ trùng bộ template: 55
- Bỏ trùng gold set: 0
- Số đơn vị (doc_id) phủ (hợp hai gold): 25
- Mỗi dòng giữ hai câu thành phần ở `parts` cho ticket 17 (harness truyền làm Câu hỏi con); câu ghép chưa tách (một phần) là baseline.
- Chạy harness (hợp nhiều tệp, in số theo tầng):
```bash
uv run python scripts/eval_retrieval.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-compound.jsonl --tier L4 --variant b0
```

## L3 liên quan (L3/llm-ref)

- Seed lấy mẫu: `20261013` (riêng với seed template; cùng seed ra cùng tệp -raw, nhưng LLM temperature 0 vẫn diễn đạt lại khác giữa hai lần gọi nên tệp -raw là bằng chứng sinh)
- Model: `gemini/gemini-3.5-flash-lite` (temperature 0, ghi trong tệp -raw)
- Bản corpus: `2026-10-08@bfc575b04422`
- Nguồn: cặp provision nối nhau bằng một **Tham chiếu chéo** (`kind = "tham_chieu"`, `level = "provision"`) trong `relations.jsonl`, cả hai provision còn index; lấy mẫu 40 cặp (không dùng gold set để chọn cặp, ADR-0009)
- Số câu: giữ 39 (tham số 40; gold mỗi câu gồm HAI provision, cả hai bắt buộc)
- Bỏ câu nêu địa chỉ pháp lý: 1
- Bỏ gần trùng bộ template: 0
- Bỏ gần trùng các bộ dev khác: 0
- Bỏ gần trùng gold set: 0
- Bỏ tự trùng: 0
- Số đơn vị (doc_id) phủ (hợp hai gold): 13
- Cỡ mẫu vẫn nhỏ: đây là mở rộng tầng L3 cho S2, KHÔNG nới quy tắc ADR-0019 (cần cỡ ~800 câu mới thấy +3 điểm có ý nghĩa).
- Chạy harness (in số theo tầng):
```bash
uv run python scripts/eval_retrieval.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-llm-ref.jsonl --tier L3/llm-ref --variant b0
```

## Đời thường / 0-hit (L2/colloquial)

- Seed lấy mẫu: `20261014` (riêng với seed template; xem ghi chú temperature 0 ở mục L3 liên quan)
- Model: `gemini/gemini-3.5-flash-lite` (temperature 0, ghi trong tệp -raw)
- Bản corpus: `2026-10-08@bfc575b04422`
- Nguồn: "vượt đèn đỏ" → "đèn tín hiệu giao thông", "phạt nguội" → "thiết bị kỹ thuật nghiệp vụ", "cà vẹt" → "giấy chứng nhận đăng ký xe", "bấm còi" → "sử dụng còi" (nhóm `zero_hit` của bảng chuẩn hoá truy vấn, ticket P3-04, trạng thái `đề xuất`); provision lấy mẫu chọn vì chứa cụm luật nguyên văn
- Số câu: giữ 36 (tham số 40; gold là provision chứa cụm luật tương ứng, câu dùng từ đời thường)
- Bỏ câu chứa nguyên cụm luật (hết 0-hit): 0
- Bỏ câu nêu địa chỉ pháp lý: 0
- Bỏ gần trùng bộ template: 0
- Bỏ gần trùng các bộ dev khác: 0
- Bỏ gần trùng gold set: 0
- Bỏ tự trùng: 4
- Số đơn vị (doc_id) phủ: 10
- Cỡ mẫu vẫn nhỏ: đây là mở rộng nhóm 0-hit cho bước chuẩn hoá truy vấn (S3b), KHÔNG nới quy tắc ADR-0019.
- Chạy harness (in số theo tầng):
```bash
uv run python scripts/eval_retrieval.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl --tier L2/colloquial --variant b0
```

## Bổ sung tay (29/10/2026)

- Tệp: `devset-v1-bo-sung.jsonl` — câu **không** sinh từ template hay LLM, thêm tay sau khi chạy thật với
  `deepseek/deepseek-v4.1-flash-1017`: câu "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?" truy hồi **trượt**
  `Điều 7 Khoản 7 Điểm c` (10 bằng chứng chỉ có xe đạp/xe chuyên dùng) nên hệ trả "không tìm thấy căn cứ".
- Gold: `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc` (Điều 7 = xe mô tô/xe gắn máy; khoản 7 = 4.000.000–6.000.000 đồng).
  Kiểm trong artifact: `168/2024/NĐ-CP:Điều7` tiêu đề "…người điều khiển xe mô tô, xe gắn máy…".
- Chạy lại `make_devset.py` **không** ghi vào tệp này (an toàn khi sinh lại dev set).
- Chạy harness (hợp tệp bằng dấu phẩy):
```bash
uv run python scripts/eval_answer.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-bo-sung.jsonl --limit 5
```
