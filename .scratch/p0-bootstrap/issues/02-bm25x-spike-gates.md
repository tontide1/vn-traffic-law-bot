# 02: Spike BM25X — kiểm 3 cổng của ADR-0006

**What to build:** Trả lời có/không cho từng cổng của ADR-0006 trên một mẫu nhỏ: BM25X (1) nhận token do tokenizer pháp lý tách sẵn mà không tokenize lại, (2) hỗ trợ bigram, (3) có wheel cho Python 3.11. Tokenizer pháp lý được viết mới (chỉ tham khảo ý tưởng từ VinaLawRAG/`reference/`, không port) vì cả BM25X lẫn fallback đều cần nó.

Mẫu thử: vài Điều của NĐ 168/2024/NĐ-CP (text gốc có sẵn trong dữ liệu raw của `reference/Agentic-RAG-Traffic-Law/`, chỉ chép làm fixture test, không phải corpus).

**Blocked by:** 01

**Status:** done

- [x] Tra API BM25X trong docs hiện hành qua ctx7 trước khi viết code (ADR-0006: không dựa vào trí nhớ)
- [x] Tokenizer pháp lý viết mới theo thiết kế trong ADR-0006 (âm tiết, NFC, chữ thường, không loại stopword), có test chứng minh giữ nguyên `168/2024/NĐ-CP` và `Điều 5` thành token nguyên vẹn và giữ token "không"
- [x] Trên fixture NĐ 168: index bằng token đã tách sẵn, truy vấn theo số hiệu và theo cụm từ trả về đúng Điều mong đợi
- [x] Ghi kết luận đạt/không đạt cho từng cổng, kèm bằng chứng (phiên bản BM25X, lệnh chạy, output)
- [x] Nếu có cổng không đạt: chọn fallback theo ADR-0006 (thư viện BM25 khác hoặc tự viết) và ghi ADR mới thay ADR-0006

Việc nhẹ, chạy được trên máy Ubuntu.

## Comments

- 05/10/2026: spike xong trên máy Arch, **cả 3 cổng đều KHÔNG đạt** (bm25x 0.3.1 mới nhất PyPI). Chưa chọn fallback — chờ chủ dự án chọn (xem câu hỏi trong chat).
  - Lưu ý tra docs: ctx7 không có trong môi trường nên dùng docs chính thức (README repo `lightonai/bm25x` + PyPI JSON), không dựa vào trí nhớ.
  - Cổng 1 (nhận token tách sẵn, không tokenize lại): KHÔNG đạt. Mọi mode (`plain`, `unicode`, `stem`, `unicode_stem`) đều `to_lowercase()` + tách theo ký tự non-alphanumeric (`src/tokenizer.rs:190-201`, `split_alphanumeric:433`); API chỉ nhận `str`, không có đường đưa token vào. Bằng chứng hành vi (`/tmp/spike312`, `tokenizer=plain`, `use_stopwords=False`): truy vấn `168/2024/NĐ-CP` chấm văn bản rời rạc ("Năm 168 ... 2024 ... NĐ ... CP") 1.1173, cao hơn văn bản chứa đúng số hiệu (1.085).
  - Cổng 2 (bigram): KHÔNG đạt. `grep -ri ngram src python/src` trong repo gốc: không có code ngram/shingle nào. Bằng chứng hành vi: truy vấn `tước quyền` chấm Điều 5 thật (hai chữ liền nhau) và văn bản rời rạc ("Quyền ... bị tước ... sử dụng") bằng điểm nhau (0.5586).
  - Cổng 3 (wheel Python 3.11): KHÔNG đạt. PyPI chỉ publish wheel `cp312` cho mọi release (0.1.5–0.3.1); `uv pip install bm25x` trên Python 3.11.15 báo `no wheels with a matching Python implementation tag (cp311)`.
  - Tokenizer pháp lý viết mới theo ADR-0006 (`src/traffic_law_chatbot/retrieval/tokenizer.py`, dùng được cho cả BM25X lẫn fallback): NFC, chữ thường, tách âm tiết, regex giữ số hiệu + địa chỉ pháp lý thành một token, không loại stopword. Test `tests/test_tokenizer.py` (5 passed) + fixture `tests/fixtures/nd168_dieu5_dieu6.txt` chép nguyên văn Điều 5–6 từ `reference/.../data/raw/173920.txt`.
  - Lệnh chạy: `uv run pytest -q`, `uv run ruff check`, `/tmp/spike312/bin/python /tmp/probe_bm25x.py` (probe chỉ nằm ở /tmp, không commit).
- 06/10/2026: chủ dự án chọn tự viết BM25 (tham khảo `~/coding/UIT-DSC-2026`, chỉ mượn ý tưởng regex số hiệu + ngram(1,2), không port). Đã viết `src/traffic_law_chatbot/retrieval/bm25.py` (thuần stdlib, nhận token tách sẵn, bigram nối khoảng trắng, scoring Lucene k1=1.5 b=0.75) + `tests/test_bm25.py` (4 test đúng 3 cổng + đầu-cuối fixture, 9 passed) + ADR-0014; ADR-0006 chuyển `superseded`. Lệnh chạy: `uv run pytest -q`, `uv run ruff check`, `uv run ruff format --check src tests`.
