# 01: Chuyển phép ghép truy hồi từ script đo vào thư viện, không đổi hành vi

**What to build:** Hiện toàn bộ phép ghép truy hồi (BM25 theo chunk, dense qua Qdrant, RRF, Tra theo địa chỉ ở các chế độ ghép `--s1-mode`, rerank) nằm trong script đo; thư viện chỉ có các mảnh rời. Chuyển phép ghép vào thư viện thành các hàm gọi được không qua CLI, **không đổi một con số đo**. Script đo còn lại là lớp vỏ mỏng: CLI, metric, in kết quả, cache kết quả trung gian giữa các biến thể. Đây là bước chuẩn bị ("làm cho thay đổi dễ trước"): các ticket sau sửa lỗi một chỗ, và có số cũ để ghim.

Kèm ba việc nhỏ không đổi hành vi (đã kiểm trên code ngày 08/10/2026):

- Help của cờ `--s1-mode` ghi "mặc định first" trong khi mặc định thật là `auto-boost` (đổi ở commit f2e1400): sửa help cho đúng giá trị mặc định và mô tả đủ bốn chế độ.
- Hàm xếp hạng S1 khai báo kiểu trả về hai phần tử nhưng trả ba (xếp hạng, kết quả phân giải, văn bản được nêu): sửa khai báo cho khớp.
- Test smoke CLI của biến thể `s1` (`tests/test_address_lookup.py::test_cli_variant_s1_chay_tren_corpus_chot`, một trong hai test đỏ ở HANDOFF §5) đỏ giả trên máy không có extra `embed`: biến thể `s1` đi qua `b2s1` → dense → `qdrant-client` (pi báo 08/10/2026). Nguyên nhân `ImportError` cũ trong HANDOFF §5 đã hết từ commit ead1dca. Test smoke b0 cùng loại (`tests/test_eval_retrieval.py::test_cli_b0_tren_corpus_chot`) **xanh** trên Ubuntu vì chỉ cần BM25, giữ nguyên.

**Đọc trước:** [spec](../spec.md) (mục Harness đo, Testing Decisions), ADR-0003, ADR-0013, HANDOFF §4 (số đo đã có), skill `test-audit` (bắt buộc trước khi sửa test).

**Chạy trên:** Ubuntu cho code, b0 và test nhắm đích (không chạy cả suite trên Ubuntu); Arch cho parity b2 / b2s1 / b2r1.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Phép ghép (BM25, dense, RRF, S1 theo từng `--s1-mode`, rerank) là hàm thư viện không phụ thuộc CLI; script đo chỉ còn CLI, metric, in kết quả, cache. Nhập thư viện không kéo `torch`/`qdrant_client` (nạp lười như hiện nay).
- [ ] Các test hiện có nạp script đo theo đường dẫn (bộ test harness, rerank, tra theo địa chỉ) vẫn xanh mà **không phải sửa**: script giữ mọi tên mà các test đó nạp.
- [ ] Parity trước/sau trên cùng Bản corpus (`2026-10-08@bfc575b04422`): chạy các lệnh dưới đây **trước khi sửa** (lưu `--out`), chạy lại **sau khi chuyển**, so từng số; hai bảng trùng khớp, hoặc ghi rõ độ lệch và nguyên nhân. Số "đã ghi" chỉ để đối chiếu xem tham chiếu còn đúng; thước đo chính là bảng trước/sau của chính lệnh.
  - Ubuntu: `uv run --extra dev python scripts/eval_retrieval.py --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-llm.jsonl --variant b0 --k 5,10 --out <json>`. Đo 08/10/2026 ở HEAD (R@5 / R@10 / MRR / nDCG@10): .3150 / .4173 / .2142 / .2621; HANDOFF §4 từng ghi b0 trùng b2 (.2992 / .1994 / .2430) là nhầm, đó là số của b2. Trên gold nháp (`--gold docs/gold/gold-100-draft.md`, chỉ để đối chiếu) b0 tái hiện đúng số cũ .375 / .263 / .2989 (R@5 / MRR / nDCG@10).
  - Arch: cùng `--gold`, `uv run --extra embed python scripts/eval_retrieval.py ... --variant b2,b2s1,b2r1 --k 5,10 --baseline b2 --out <json>`. Đã ghi (R@5 / R@10 / MRR / nDCG@10): b2 .2992 / .3858 / .1994 / .2430; b2s1 với `auto-boost` (mặc định) .6220 / .6693 / .5780 / .5995 (f2e1400); b2r1 R@5 .2520, MRR .1492, R@10 không đổi (ead1dca).
  - Arch: `--gold docs/gold/devset-v1-llm-addr.jsonl --variant b2,b2s1`. Đã ghi: b2 .7857 / .7857 / .5738 / .6271; b2s1 .8571 / .8571 / .7321 / .7638.
- [ ] Một test `integration` (tự skip khi thiếu extra `embed` hoặc Qdrant) ghim số union của b2 và b2s1 ở trên. Test này **tạm thời**: ticket 09 thay bằng baseline mới sau khi thống nhất đơn vị.
- [ ] Help `--s1-mode` đúng giá trị mặc định; khai báo kiểu trả về của hàm xếp hạng S1 khớp giá trị trả.
- [ ] Test smoke `s1` không còn đỏ giả khi thiếu extra `embed`: đánh dấu `integration` và tự skip (cùng cách các test `integration` hiện có); dùng `test-audit` trước khi sửa; không làm yếu test, trên Arch nó vẫn chạy và xanh.
- [ ] `ruff check` sạch; chỉ chạy test nhắm đích trên Ubuntu và ghi rõ "chưa chạy full suite".
