---
status: accepted
date: 2026-10-05
---

# Một chunk trúng gold provision khi cùng nhánh trong cây cấu trúc

Chunk được tách thích ứng (ADR-0003), nên provision của chunk thường không trùng khớp với gold provision. Khi tính Recall@k, MRR và nDCG, một chunk được coi là trúng một gold provision nếu provision của chunk là chính gold provision, là tổ tiên của nó (chunk chứa gold), hoặc là con cháu của nó (chunk nằm trong gold). Với câu hỏi có nhiều gold provision, Recall là tỷ lệ gold provision được trúng.

## Considered Options

- **Chỉ trúng khi trùng khớp**: bị loại, vì một gold Khoản dài bị tách thành các chunk Điểm sẽ không bao giờ trúng.
- **Chỉ trúng khi chunk là gold hoặc tổ tiên của gold**: bị loại vì cùng lý do trên.

## Consequences

- Một chunk ở mức Điều chứa nhiều Khoản vẫn được tính trúng; chunk chỉ ở mức Điều khi Điều đủ ngắn để không bị tách, nên độ "rộng" của một lần trúng có giới hạn.
- Mọi con số trong báo cáo đồ án phụ thuộc quy tắc này; đổi quy tắc thì phải chạy lại toàn bộ bảng ablation.
- **Addendum 12/10/2026:** gold bị bãi bỏ toàn bộ nên không chunk nào cùng nhánh trong index (ví dụ `151/2024/NĐ-CP:Điều18`) là gold **không thể trúng**, không phải lỗi retriever. Các câu như vậy ở lại trong gold set nhưng **loại khỏi mẫu số Recall/MRR/nDCG** và được đo riêng bằng Ghi chú hiệu lực S3a (đã bị bãi bỏ bởi …). Danh sách lấy từ cùng phép kiểm với `unretrievable_golds` (`scripts/eval_retrieval.py`); gold set nháp hiện có 5 câu (55, 56, 96, 97, 98).
- **Addendum 04/11/2026 — phép so nhiều arm phải cùng mẫu số, ngoại lệ chỉ cho bảng RQ4.** Luật gốc bỏ gold không thể trúng **theo từng** arm; giữ nguyên cho RQ1/RQ2/RQ3 (số đã công bố). Nhưng khi **so nhiều arm chunking trên cùng một bảng** thì luật đó làm mẫu số lệch: gold `151/2024/NĐ-CP:Điều25.Khoản1` (bị bãi bỏ, cha `Điều25` còn hiệu lực) bị loại ở A0 — A0 chỉ có chunk Khoản 2/4/5 nên không cùng nhánh — nhưng được giữ ở A1/A2/A3/A3b vì có chunk/span phủ `Điều25`. Kết quả: 255 câu so với 256 câu, và Recall trung bình chia trên hai tập câu khác nhau ⇒ Δ không đọc được. Chốt: bảng RQ4 dùng cờ `--drop-gold` — **mỗi lần 2 tham số** `<qid> <provision_id>`, lặp được (không dùng dạng ghép một chuỗi: cả `qid` lẫn `provision_id` đều chứa `:` nên không parse chắc chắn được) — áp **sau** `scored_golds`; loại câu `devset-v1-llm-addr:4` cùng gold trên khỏi **mọi** arm ⇒ **255 câu / 334 gold tuple / 237 provision gold duy nhất**, câu hết gold thì loại hẳn. Cờ này **cấm** dùng cho RQ1/RQ2/RQ3; mẫu số và việc loại câu phải ghi ngay dưới bảng. `paired_bootstrap` vẫn ghép theo giao `qid` (nay là toàn bộ 255 câu). Ghi chú giữ nguyên: A3b chỉ phủ tối đa 0,613 ở `236/2026/NĐ-CP:Điều6` nên không trúng được ở X = 1,0 — đó là giới hạn của arm, không phải lỗi retriever. Không đổi ADR-0019 và ADR-0029.
