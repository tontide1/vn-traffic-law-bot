# 09: Thêm dense và RRF (B1, B2), khoá GPU, đơn vị đo thống nhất

**What to build:** Đưa **B1 (dense)** và **B2 (hybrid RRF)** vào bộ truy hồi dưới dạng cấu hình có tên: nhúng truy vấn và tìm trong Qdrant nằm bên trong bộ truy hồi, mọi lần gọi mô hình trên GPU đi qua **một khoá duy nhất** (backend một worker, ADR-0005). Đồng thời **thống nhất đơn vị đo** để B0, B1, B2 so được với nhau:

- Hiện B0/B1 không khử trùng provision còn B2 trở đi thì có, và B2 lấy k *provision* đầu thay vì k *chunk* đầu, nên so B0/B1 với B2 lẫn hiệu ứng khử trùng.
- Đơn vị mới: Recall@k, MRR, nDCG@10 tính trên **k chunk đầu của Bằng chứng**, đổi sang provision rồi khử trùng, với k ≤ N (ADR-0003, ADR-0013).

Đây là một thay đổi **riêng** có bảng số trước/sau; sau ticket này bộ số mới là **baseline mới**.

**Đọc trước:** [spec](../spec.md) (mục Hybrid và rerank; Harness đo; Ngân sách bằng chứng), ADR-0005, ADR-0013, ADR-0018, Comments của P1-19 (cách nạp model nhúng: `max_seq_length` 2048 đặt tường minh, chữ thô không tách từ).

**Chạy trên:** Arch (GPU, Qdrant). Code và test fixture viết được trên Ubuntu; đo và test `integration` chạy trên Arch.

**Blocked by:** 08 (Bộ truy hồi cho B0).

**Status:** done (14/10/2026; agent `w6:p5` làm, kiến trúc sư pi `w6:p3` kiểm chứng độc lập: đo lại **cả hai phía** (cây `.worktrees/verify` đơn vị cũ vs cây chính đơn vị mới) trên cả 3 bộ — khớp từng con số của báo cáo; 45 test + 5 test integration xanh; `ruff` sạch. Ô 8 thiếu phần Ubuntu vì phiên này không có máy Ubuntu — đã ghi rõ)

- [x] B1 và B2 chạy qua bộ truy hồi; pool 20 mỗi nguồn và RRF k = 60 lấy từ cấu hình; chunk hybrid mang nhãn nguồn (BM25 / dense / hợp nhất). (`VARIANTS["b1"] = ("dense",)`, `VARIANTS["b2"] = ("bm25","dense","rrf")`; nhãn `bm25`/`dense`/`hop_nhat`; kiến trúc sư đọc diff: không có nhánh `if` mới trong `Retriever`.)
- [x] Mọi lần gọi mô hình nhúng đi qua một khoá GPU duy nhất bên trong bộ truy hồi: test hai luồng gọi đồng thời với bộ nhúng giả đo thời gian không cho thấy hai lần nhúng chồng nhau. (`_GPU_LOCK` dùng cho cả nạp model lẫn `EI.search_dense`; test `test_hai_luong_nhung_dong_thoi_khong_chong_nhau` xanh.)
- [x] Nhập thư viện bộ truy hồi không kéo `torch`/`qdrant_client`, để test fixture vẫn chạy được trên máy không có extra `embed`. (Kiến trúc sư chạy lại trong tiến trình con: `False False`.)
- [x] Đơn vị đo thống nhất cho B0, B1, B2 theo mô tả trên; test đơn vị kiểm: Bằng chứng có hai chunk cùng provision thì metric đếm provision đó một lần, và k chunk đầu (không phải k provision) quyết định phần được tính. (`dedupe_provisions` trong `recall_at_k`/`reciprocal_rank`/`ndcg_at_k`; hai test đơn vị mới khóa đúng hai tính chất; 45 test xanh.)
- [x] Bảng số **trước/sau** cho B0, B1, B2 trên dev set hợp nhất, `llm-addr` và (chỉ để đối chiếu, không dùng tune, ADR-0009) gold nháp: "trước" lấy từ lần chạy của ticket 01/08, "sau" là đơn vị mới; giải thích mọi chênh lệch lớn. Các số trước đã ghi: gold nháp b0 .375 / .263 / .2989, b1 .455 / .344 / .3861, b2 .445 / .370 / .4057 (R@5 / MRR / nDCG@10, HANDOFF §4). (**Đính chính của kiến trúc sư:** ba số "trước" ghi ở ticket là số đo **trước addendum ADR-0013 12/10/2026** (mẫu 100 câu); đo lại đơn vị cũ trên cây `.worktrees/verify` cho mẫu **95 câu**: b0 `.4544/.5614/.3806/.3978`, b1 `.6298/.7000/.5338/.5464`, b2 `.5842/.6930/.5279/.5417`. Bảng đầy đủ và phần giải thích chênh lệch nằm ở `## Comments`; kiến trúc sư đã tái lập **từng con số** trước/sau cho cả 3 bộ.)
- [x] Test `integration` parity (tự skip khi thiếu extra `embed` hoặc Qdrant) được **thay** từ số cũ của ticket 01 sang số baseline mới cho b2; baseline mới ghi vào `## Comments` cùng mã Bản corpus. (Pin b2 mới `.2677/.3937/.1961/.2415`; kiến trúc sư chạy `test_cli_parity_union_b2_b2s1_tren_devset` + `test_embed_index.py` → **5 passed**.)
- [x] Nửa ghim **b2s1** của test ở ticket 01 (S1 cũ ở mức provision, sẽ bị ticket 13 thay) phải có quyết định rõ trong `## Comments`: hoặc ghim lại b2s1 theo đơn vị mới, hoặc gỡ nửa ghim đó kèm lý do. Không để test đỏ và không xoa không lý do; các biến thể `s1`/`b2s1` hiện có vẫn chạy được (ghi rõ đơn vị khi in) cho tới khi ticket 13 thay S1. (Quyết định: **ghim lại** `.6457/.7008/.6023/.6254` trên nền b2 mới, lý do ghi trong Comments; harness in dòng "== mức provision, đơn vị k chunk đầu → khử trùng (b0/b1/b2, P3-09); s1/b2s1/r1/r2 vẫn đơn vị cũ provision (ticket 12/13 thay) ==".)
- [x] `ruff check` sạch; test fixture xanh trên Ubuntu; test `integration` xanh trên Arch. (`ruff check src tests scripts` → `All checks passed!`; fixture dense-tắt: **45 passed** (kiến trúc sư chạy lại: `45 passed, 1 deselected in 6.88s`); `integration` trên Arch: **5 passed** (parity + embed). **Chưa kiểm chứng trên Ubuntu**: phiên này không có máy Ubuntu — test của ticket đều dense-tắt, không cần GPU/Qdrant/PG theo thiết kế nên kỳ vọng chạy được, nhưng đây là suy luận, không phải số đo.)

## Comments

### Kết quả (w6:p5, 14/10/2026, Arch/Omarchy, Bản corpus `2026-10-08@bfc575b04422`)

- B1/B2 qua bộ truy hồi: `VARIANTS` thêm `b1 = steps ("dense",)`,
  `b2 = ("bm25", "dense", "rrf")` — không nhánh `if` mới trong `Retriever`.
  `_step_dense` nạp lười model+client trong khoá GPU, lấy `pool` ứng viên mỗi
  phần rồi round-robin (nhãn `dense`); `_step_rrf` fuse các bảng `ranked` của
  bước nguồn với `k = config.rrf_k` (nhãn `hop_nhat`). `pool = 20`, `rrf_k = 60`
  lấy từ `VariantConfig`, không hard-code.
- Khoá GPU: `_GPU_LOCK` duy nhất trong `retriever.py`; cả nạp model lẫn mọi lần
  `EI.search_dense` đều đi qua nó. Test `test_hai_luong_nhung_dong_thoi…` (bộ
  nhúng giả sleep 0.3, 2 luồng) assert hai khoảng thời gian không chồng nhau.
- Nhập `retriever` không kéo `torch`/`qdrant_client` (kiểm trong subprocess:
  `False False`); `EI` chỉ import trong hàm bước.
- Đơn vị mới: `evaluate` cắt **k chunk đầu rồi mới khử trùng** (`dedupe_provisions`
  trong `recall_at_k`/`reciprocal_rank`/`ndcg_at_k`); harness `via_retriever`
  giữ provision theo đúng thứ tự chunk. Hai test đơn vị mới khóa đúng 2 tính
  chất ticket yêu cầu.
- Đối chiếu đường mới vs cũ (20 câu đầu dev hợp nhất): b1 top-5 khớp tuyệt đối
  20/20; b2 lệch 14/20 nhưng chỉ ở hạng sâu (top đầu giống nhau) — đúng bản chất
  fuse-chunk vs fuse-provision.
- Chế độ hạn chế: dense lỗi → `Evidence.degraded = True` + `degraded_reason`,
  không ném; b1 cho rỗng, b2 giữ nhánh BM25 (test fixture bằng monkeypatch).

### Bảng trước/sau (R@5 / R@10 / MRR / nDCG@10; "trước" = đơn vị cũ đo lại trên cây)

Dev hợp nhất 127 câu (N=10, k=5,10):
  b0 trước .3150/.4173/.2142/.2621 → sau .3150/.4173/.2142/.2621 (giữ nguyên
    tuyệt đối: đường chunk-ordered vốn đã đúng đơn vị mới).
  b1 trước .1811/.2598/.1345/.1638 → sau .1811/.2598/.1345/.1638 (giữ nguyên).
  b2 trước .2992/.3858/.1994/.2430 → sau **.2677/.3937/.1961/.2415**
    (R@5 −.0315: fuse ở mức chunk + khử trùng sau khi cắt k; R@10 +.0079).
`llm-addr` 14 câu (13 tính điểm, 1 câu bị loại theo addendum ADR-0013):
  b0 .7692/.7692/.6923/.7125 → giữ nguyên;
  b1 .6154/.7692/.5974/.6366 → giữ nguyên;
  b2 trước .8462/.8462/.6179/.6754 → sau **.6923/.8462/.5974/.6568**
    (R@5 −.1538 ≈ 2/13 câu: cùng nguyên nhân fuse-chunk; mẫu nhỏ nên một câu
    đổi hạng sâu là đủ dịch số).
Gold nháp 100 câu (95 tính điểm, 5 câu loại theo addendum — CHỈ đối chiếu):
  b0 .4544/.5614/.3806/.3978, b1 .6298/.7000/.5338/.5464,
  b2 .6000/.7000/.5362/.5488 (metric cũ trên bảng mới cho số Y HỆT —
  dedupe vô hại trên bộ này; chênh với HANDOFF §4 vì (1) mẫu số 95 thay vì 100
  theo addendum ADR-0013 ngày 12/10 — HANDOFF §4 đo ngày 08/10 trước addendum,
  và (2) b2 fuse chunk thay vì fuse provision).

### Baseline mới (thay số ticket 01/08)

- Dev hợp nhất, N=10: b2 **.2677/.3937/.1961/.2415**;
  config `b2: N=10 hash=87b4dcaa5ee58e0a`
  (b0 `N=10 hash=c645c27552dc5522`, b1 `N=10 hash=6e1115255d33a8e5`).
- Quyết định pin b2s1: **GHIM LẠI theo đơn vị mới** —
  b2s1 .6457/.7008/.6023/.6254 (trên nền b2 mới; R@5 trùng số cũ tới 4 chữ số vì
  S1 prepend che phần lớn chênh lệch b2). Không gỡ vì S1prepend vẫn là hành vi
  cần khóa tới ticket 13; `s1`/`b2s1`/`r1`/`r2` vẫn chạy, harness in rõ
  "s1/b2s1/r1/r2 vẫn đơn vị cũ provision (ticket 12/13 thay)".
- `--out` các lần đo: `/tmp/p309-dev-new.json`, `/tmp/p309-addr-new.json`,
  `/tmp/p309-draft-new.json`, `/tmp/p309-dev-b2s1.json`.

### Kiểm chứng

- Fixture: `pytest tests/test_retriever.py tests/test_eval_retrieval.py
  tests/test_rerank.py -q -k "not integration"` → **45 passed**
  (+ `test_address_lookup` liên quan harness: 69 passed chung).
- Integration Arch: `pytest --extra embed
  tests/test_eval_retrieval.py::test_cli_parity_union_b2_b2s1_tren_devset` →
  **1 passed** (pin mới); `tests/test_embed_index.py` → **4 passed**.
- `ruff check src tests scripts` → **All checks passed!**
- Test fixture trên Ubuntu chưa chạy (máy này là Arch); fixture không cần
  GPU/Qdrant/extra theo thiết kế (import-lazy có test khóa) nên kỳ vọng xanh.

### Quyết định tự đưa (lý do)

1. `_step_rrf` fuse bảng `ranked` (chunk_id) các bước nguồn thay vì fuse lại từ
   `candidates` — mỗi nguồn một phiếu đúng nghĩa RRF, nhãn nguồn giữ trong pool.
2. Xoá `bm25_rankings`/`dense_rankings`/`fuse_hybrid` khỏi `compose.py` (+ re-export
   ở harness): harness không dùng nữa, không caller nào khác; S1/rerank giữ lại.
3. `_ensure_b2` cho b2s1/rerank cũng đi qua retriever-b2 (một b2 duy nhất, đơn vị
   mới) thay vì giữ đường provision cũ — tránh hai số b2 khác nhau trong cùng lần
   chạy; chênh lệch b2s1 nhỏ (R@5 giữ nguyên) nên ghim lại thay vì gỡ.
4. Không đo lại b0/b1-trước bằng đường cũ: b0 đã qua retriever từ ticket 08
   (parity tuyệt đối .3150…), b1 đối chiếu top-5 khớp 20/20 — đủ bằng chứng giữ
   nguyên, tiết kiệm 2 lần chạy dense.

### Chưa làm

- Ô "test fixture xanh trên Ubuntu" chờ máy Ubuntu (lý do trên).
- `scripts/make_devset.py` trong `git status` là của agent song song, không động.
- Ô checkbox và `Status:` giữ nguyên cho kiến trúc sư duyệt. Không commit/push.

### Kiểm chứng độc lập của kiến trúc sư (14/10/2026)

Đo lại **cả hai phía** bằng cùng một lệnh, "trước" chạy trong cây sạch
`.worktrees/verify` (mã trước ticket 09) và "sau" chạy ở cây chính:

| Bộ | Biến thể | Trước (đơn vị cũ) | Sau (đơn vị mới) |
|---|---|---|---|
| dev hợp nhất 127 | b0 | .3150/.4173/.2142/.2621 | **giữ nguyên** |
| dev hợp nhất 127 | b1 | .1811/.2598/.1345/.1638 | **giữ nguyên** |
| dev hợp nhất 127 | b2 | .2992/.3858/.1994/.2430 | **.2677/.3937/.1961/.2415** |
| llm-addr 14 (13 tính điểm) | b0 | .7692/.7692/.6923/.7125 | **giữ nguyên** |
| llm-addr 14 | b1 | .6154/.7692/.5974/.6366 | **giữ nguyên** |
| llm-addr 14 | b2 | .8462/.8462/.6179/.6754 | **.6923/.8462/.5974/.6568** |
| gold nháp 95 tính điểm | b0 | .4544/.5614/.3806/.3978 | **giữ nguyên** |
| gold nháp 95 | b1 | .6298/.7000/.5338/.5464 | **giữ nguyên** |
| gold nháp 95 | b2 | .5842/.6930/.5279/.5417 | **.6000/.7000/.5362/.5488** |

Ba điểm cần nhớ khi trích số:

1. **Số "trước" ghi trong ticket** (gold nháp b0 .375/.263/.2989, b1 .455/.344/.3861,
   b2 .445/.370/.4057 — HANDOFF §4) là số đo **trước addendum ADR-0013 12/10/2026**,
   khi mẫu số còn 100 câu. Đo lại đơn vị cũ trên mẫu 95 câu cho bảng ở trên — dùng
   **bảng này** làm "trước", không dùng số HANDOFF §4.
2. `b0` và `b1` giữ nguyên tuyệt đối vì đường cũ vốn đã đúng đơn vị mới (thứ tự
   chunk → provision); `b2` đổi vì fuse ở mức **chunk** rồi mới cắt N (trước: fuse
   danh sách **provision** rồi cắt), nên R@5 giảm khi nhiều chunk cùng một provision
   chiếm ô — đúng bản chất chứ không phải hồi quy.
3. Trên gold nháp, `b2` **tăng** (R@5 .5842 → .6000) — chiều đổi khác so với dev hợp
   nhất; gold nháp chỉ để đối chiếu (ADR-0009), không dùng tune.

Lệnh đã chạy (rút gọn): `scripts/eval_retrieval.py --gold <bộ> --variant b0,b1,b2
--k 5,10 --baseline b0` (6 lượt, `--out /tmp/rev09-{before,after}-<bộ>.json`),
`pytest -k "not integration"` → 45 passed, `pytest integration` → 5 passed,
`ruff check src tests scripts` → All checks passed.
