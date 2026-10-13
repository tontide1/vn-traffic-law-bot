# 10: Khởi động an toàn: so mã Bản corpus giữa artifact, Qdrant và PG

**What to build:** Khi khởi động, bộ truy hồi so **mã Bản corpus** của ba nguồn: artifact (tệp chunk và provision), payload các điểm trong Qdrant, và PG. Lệch thì **từ chối chạy** với thông báo nêu cả ba mã; có cờ dev cho phép bỏ qua (kèm cảnh báo to). Mục đích: không bao giờ trả trích dẫn sai địa chỉ mà không ai biết vì Qdrant, PG và artifact thuộc ba lần build khác nhau. Lỗi dữ liệu (thiếu artifact, thiếu tệp chunk) cũng phải báo to và rõ lúc khởi động thay vì trả kết quả sai.

Một nguồn **không truy cập được** (Qdrant hoặc PG đang tắt) khác với một nguồn **lệch mã** (chủ dự án chốt 08/10/2026): không truy cập được thì ghi cảnh báo và vết, **không** từ chối khởi động; Qdrant tắt thì bộ truy hồi vào chế độ hạn chế (ticket 11). Chỉ lệch mã mới từ chối.

**Đọc trước:** [spec](../spec.md) (mục Dữ liệu lúc chạy; user story 30, 41, 54), ADR-0008 (addendum artifact), ADR-0009 (mã Bản corpus), Comments của P1-19 và P1-20 (payload Qdrant và bảng PG đều mang mã Bản corpus).

**Chạy trên:** Ubuntu cho phần so sánh (ba nguồn giả); Arch cho test `integration` với Qdrant và PG thật. Chỉ chạy test nhắm đích trên Ubuntu.

**Blocked by:** 02 (Tệp chunk sẵn sàng index), 09 (Thêm dense và RRF).

**Status:** done (14/10/2026; opencode `w6:pG` làm trên nhánh `t10`, kiến trúc sư `w6:p3` kiểm chứng độc lập trên nhánh rồi merge `--no-ff` ở `323b708`: 31 test + 1 integration Qdrant xanh; **PG thật cũng đã kiểm** — ba nguồn cùng mã `2026-10-08@bfc575b04422`, `chunks = qdrant = 3190`, PG 50/32.040/4.947 hàng + view `relations_both`)

- [x] Ba mã trùng thì khởi động bình thường; mã được ghi vào vết của mọi Bằng chứng. (`test_ba_nguon_trung_thi_khoi_dong_binh_thuong`; `test_ma_ban_corpus_co_trong_vet_moi_bang_chung_khong_can_dich_vu`: đường mặc định vẫn có `trace["startup"]`.)
- [x] Lệch ở bất kỳ nguồn nào thì từ chối khởi động; thông báo nêu mã của cả ba nguồn và nguồn nào lệch (test với ba nguồn giả, chạy được không cần dịch vụ). (`test_lech_ma_thi_tu_choi_voi_thong_bao_neu_ca_ba_ma`: message có cả ba mã + dòng `nguồn lệch: qdrant, pg`.)
- [x] Collection Qdrant chứa lẫn điểm của hai Bản corpus, hoặc số điểm khác số chunk của tệp chunk, bị phát hiện là lệch. (`test_qdrant_lan_hai_ma_bi_phat_hien_la_lech`, `test_so_diem_qdrant_khac_so_chunk_bi_phat_hien_la_lech`.)
- [x] Cờ dev cho phép bỏ qua kiểm tra và in cảnh báo rõ; mặc định không bật. (`TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1` → `skipped=True` + `CẢNH BÁO` ở stderr; env rỗng ⇒ vẫn từ chối.)
- [x] Nguồn không truy cập được: ghi cảnh báo và đánh dấu "kiểm chưa đủ" trong vết, không từ chối; test với Qdrant giả bị ngắt (quyết định ở trên). (`test_nguon_khong_truy_cap_duoc_chi_canh_bao_khong_tu_choi[qdrant|pg]` → `complete=False`, `mismatch=[]`; `test_qdrant_gia_bi_ngat_thi_bang_chung_van_tra_va_danh_dau_chua_du`.)
- [x] Thiếu artifact hoặc thiếu tệp chunk: báo lỗi nêu rõ tệp thiếu và cách dựng lại, không trả kết quả. (`test_thieu_tep_chunk_thi_bao_loi_kem_cach_dung_lai[thư mục rỗng|không tồn tại]`: message có `chunks.jsonl` + tên mô-đun dựng lại. Thiếu `documents.jsonl`/`provisions.jsonl` = "kiểm chưa đủ" vì fixture nhỏ chỉ có tệp chunk.)
- [x] Test `integration` trên Arch với Qdrant và PG thật cho kết quả khớp `2026-10-08@bfc575b04422`; `ruff check` sạch. (Qdrant thật: `test_qdrant_that_khop_ma_ban_corpus_va_so_diem` ✓. **PG thật: kiến trúc sư tự nối trực tiếp** (mặc định `traffic`, khớp `docker-compose.yml`): `documents 50 / provisions 32.040 / relations 4.947` + view `relations_both`, mã `2026-10-08@bfc575b04422`, và `startup.verify(sources=LIVE_SOURCES)` → `complete=True` cho cả ba nguồn. Lưu ý: nối **bằng env của `.env` thì FAIL** (auth) — xem HANDOFF §B.3, đây là việc chủ dự án quyết, không phải lỗi mô-đun.)

## Comments

### Đã làm (14/10/2026, Arch/Omarchy, opencode `w6:p3` từ worktree `.worktrees/t10`, nhánh `t10`)

- **Mô-đun mới `src/traffic_law_chatbot/retrieval/startup.py`** — toàn bộ logic kiểm:
  - `verify(artifacts=None, *, corpus_code=None, chunk_count=None, sources=None,
    allow_mismatch=None, env=None) -> dict` là **một cửa duy nhất**. `sources` là
    `{tên: reader}` với `reader() -> SourceFacts(codes, points)`; nguồn không truy cập
    được thì reader ném `SourceUnavailable`.
  - `qdrant_facts()` đọc số điểm + mã trong payload (`embed_index.count_points`/
    `scroll_payloads`); `pg_facts()` đọc `db.load.current_corpora`. `LIVE_SOURCES =
    {"qdrant": qdrant_facts, "pg": pg_facts}` để sản phẩm truyền vào.
  - Lệch ⇒ `CorpusMismatchError` nêu **cả ba mã** + `nguồn lệch:` + (khi số điểm khác
    số chunk) dòng "số điểm Qdrant (n) ≠ số chunk (m)". Nguồn không truy cập được ⇒
    cảnh báo ra stderr + `complete=False` + "kiểm chưa đủ" trong `warnings`, không ném.
  - Cờ dev `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH` (mặc định tắt) bỏ qua kiểm, in cảnh báo.
- **Hook tối thiểu trong `Retriever`** (`retriever.py`): `build(artifacts, *, sources=None)`
  gọi `verify(directory, corpus_code=code, chunk_count=len(chunks), sources=sources)`;
  `__init__(..., startup=None)` giữ vết; `search` thêm `trace["startup"]` cho **mọi**
  Bằng chứng.
- **`tests/test_startup.py`** — 13 test không cần dịch vụ (ba nguồn giả) + 1 test
  `integration` với Qdrant thật; PG dùng nguồn giả.

### Quyết định tự chốt (kèm lý do)

1. **`sources` phải truyền tường minh; mặc định của `Retriever.build` là `{}`.** Buộc
   phải vậy, không phải chọn cho tiện: fixture `tests/fixtures/p3-artifacts` có mã
   `2099-01-01@fixturep308` nên nếu `build` mặc định gọi Qdrant thật (đang chạy, mã
   `2026-10-08@bfc575b04422`) thì **lệch** và mọi test của ticket 08 đỏ; còn gọi PG thì
   `psycopg` vào `sys.modules`, phá `test_truy_hoi_khong_phu_thuoc_postgres` (US 37) và
   quy tắc "test dense-tắt không cần dịch vụ" (US 39, spec Testing Decisions). Sản phẩm
   (P4) truyền `sources=startup.LIVE_SOURCES`; harness `scripts/eval_retrieval.py` giữ
   nguyên vì không đụng được `scripts/**`.
2. **Thiếu `documents.jsonl`/`provisions.jsonl` là ghi chú "kiểm chưa đủ", không từ
   chối**: fixture nhỏ (ticket 08) chỉ có `chunks.jsonl` và bộ truy hồi chỉ cần tệp
   chunk; **thiếu thư mục artifact hoặc tệp `chunks.jsonl` mới là lỗi** nêu đường dẫn +
   cách dựng lại (thông báo của `chunk_file.read_chunks`).
3. **Collection Qdrant rỗng = nguồn không truy cập được (cảnh báo), không phải lệch**:
   chưa nạp chỉ mục không phải "hai Bản corpus khác nhau".
4. **`complete` chỉ True khi không nguồn nào hỏng và không lệch** (không phải chỉ cần
   một nguồn khớp).

### Kiểm chứng đã chạy

```
PYTHONPATH=$PWD/src .venv/bin/python -c "import ...startup as s; print(s.__file__)"
  → /home/tontide1/coding/vn-traffic-law-bot/.worktrees/t10/src/.../startup.py   (đúng worktree)
PYTHONPATH=$PWD/src .venv/bin/python -m pytest tests/test_startup.py -q
  → 14 passed in 1,39 s
PYTHONPATH=$PWD/src .venv/bin/python -m pytest -q -m integration tests/test_startup.py
  → 1 passed, 13 deselected in 1,35 s   (Qdrant thật: mã khớp, 3190 điểm = 3190 chunk)
PYTHONPATH=$PWD/src .venv/bin/python -m pytest tests/test_retriever.py -q
  → 17 passed in 0,91 s   (không hồi quy ticket 08/09)
PYTHONPATH=$PWD/src .venv/bin/python -m pytest "tests/test_eval_retrieval.py::test_cli_b0_tren_corpus_chot" -q
  → 1 passed in 2,02 s
.venv/bin/ruff check src tests
  → All checks passed!
```

### PG chưa kiểm với test

Mọi ca PG dùng **nguồn giả** (container dev lệch `.env`, chủ dự án chưa quyết — xem
`HANDOFF.md` §6.3). Kiểm phụ **không phải test** (một lần, máy này):
`startup.verify(sources=startup.LIVE_SOURCES)` → `complete=True`, ba nguồn cùng
`2026-10-08@bfc575b04422`, `chunks=qdrant=3190`; **không** ghim vào test vì chưa có
quyết định về container.

