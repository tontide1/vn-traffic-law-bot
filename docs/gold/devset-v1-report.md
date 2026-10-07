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
