---
status: accepted
date: 2026-10-05
supersedes: [0006]
---

# Tự viết BM25 thuần stdlib thay BM25X

Spike P0-02 (`.scratch/p0-bootstrap/issues/02-bm25x-spike-gates.md`) cho thấy
BM25X 0.3.1 trượt cả 3 cổng: mọi mode đều lowercase + tách lại theo ký tự
non-alphanumeric (số hiệu `168/2024/NĐ-CP` bị chẻ thành 4 term, văn bản rời
rạc chấm cao hơn văn bản chứa đúng số hiệu); không có code ngram nào (truy
vấn `tước quyền` chấm văn bản liền nhau và rời rạc bằng điểm nhau); PyPI chỉ
publish wheel `cp312`, project dùng Python 3.11. ADR-0006 chuyển sang
`superseded`.

## Considered Options

- **rank-bm25**: bị loại, vì thêm dependency mà vẫn phải tự thêm bigram ở
  tokenizer; lợi ích so với tự viết không đáng kể ở corpus vài nghìn chunk.
- **bm25s**: bị loại, vì cũng có tokenizer riêng, phải spike lại 3 cổng.
- **Build bm25x từ source cho 3.11**: bị loại, vì tốn toolchain Rust mà cổng
  1–2 vẫn trượt.

## Consequences

- `retrieval/bm25.py` nhận đúng output của tokenizer pháp lý (list token tách
  sẵn), không bao giờ tokenize lại; tự sinh bigram nối bằng khoảng trắng để
  xấp xỉ từ ghép; scoring BM25 Lucene (`k1=1.5`, `b=0.75`, IDF
  Robertson–Spärck Jones), mượn ý tưởng regex số hiệu và `ngram(1,2)` từ
  UIT-DSC-2026 (chỉ mượn ý tưởng, code viết mới, không port).
- Dòng baseline B0 ở P2 dùng engine này; tham số `k1`/`b` được tinh chỉnh trên
  dev set (ADR-0009), không đổi engine.
