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
