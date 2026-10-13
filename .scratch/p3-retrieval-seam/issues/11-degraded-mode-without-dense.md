# 11: Chế độ hạn chế khi dense không dùng được

**What to build:** Khi dense (Qdrant hoặc mô hình nhúng) không dùng được ở một lần gọi, bộ truy hồi **hạ cấp thay vì lỗi**: trả Bằng chứng từ BM25 (cộng các bước cấu trúc khi chúng đã có, ticket 13–15), kèm **cờ chế độ hạn chế** và lý do trong vết. Hạ cấp theo từng lần gọi và tự phục hồi khi dense trở lại, không cần khởi động lại. Người tự host nhờ vậy vẫn hỏi được lúc xử lý sự cố; người dùng cuối nhờ cờ này (tầng trên render) mà không hiểu thiếu kết quả là "không có quy định". Cách báo người dùng và cách generator xử lý thuộc chủ đề 2, ngoài ticket này.

Các nguyên nhân hạ cấp cần phủ: Qdrant không kết nối hoặc lỗi giữa chừng; mô hình nhúng chưa nạp hoặc lỗi nạp; máy không có extra `embed` (ví dụ profile không GPU).

**Đọc trước:** [spec](../spec.md) (mục Chế độ hạn chế; user story 12, 45, 54), ADR-0008 (profile `cpu`, `gpu`), ADR-0004.

**Chạy trên:** Ubuntu (dense giả bị lỗi; không cần GPU); chỉ chạy test nhắm đích.

**Blocked by:** 09 (Thêm dense và RRF).

**Status:** done (14/10/2026; pi `w6:pF` làm trên nhánh `t11`, kiến trúc sư `w6:p3` kiểm chứng độc lập trên nhánh rồi merge `--no-ff` ở `6dd79c9`: 45 test xanh, ruff sạch, đường thành công ghim đúng 10 chunk của ticket 09. **Ticket 09 đã làm sẵn** cơ chế hạ cấp cơ bản; ticket này hoàn thiện phần còn thiếu)

- [x] Dense lỗi (Qdrant ngắt, mô hình không nạp, thiếu extra) thì Bằng chứng vẫn đủ N chunk từ BM25, cờ hạn chế bật, lý do ghi vào vết; không ném lỗi ra ngoài. (`test_ba_nguyen_nhan_dense_loi_deu_ha_cap_sach`, tham số hoá 3 ca `qdrant-ngat`/`model-khong-nap`/`thieu-extra-embed`: đủ `BUDGET` chunk BM25, `degraded is True`, tên lớp lỗi trong `degraded_reason`; kiến trúc sư chạy lại: xanh.)
- [x] Hạ cấp theo từng lần gọi: dense giả lỗi rồi hết lỗi thì lần gọi sau trở lại hybrid, không cần dựng lại bộ truy hồi (test). (`test_dense_loi_nua_chung_ha_cap_sach_roi_tu_phuc_hoi`: lần sau `degraded is False`, `steps["dense"]["candidates"] >= 1`, `load_model` gọi đúng 1 lần.)
- [x] Khi dense bình thường, cờ hạn chế tắt và kết quả không đổi so với ticket 09 (test). (`test_chunk_hybrid_mang_nhan_nguon` ghim nguyên danh sách 10 cặp `(chunk_id, rank)` của ticket 09 + `trace["degraded"] is False`/`None`.)
- [x] Dense lỗi một nửa chừng (nhúng xong nhưng Qdrant lỗi, hoặc ngược lại) vẫn hạ cấp sạch, không để trạng thái lửng (khoá GPU được nhả). (Cùng test trên: phần 1 nhúng xong, phần 2 lỗi `ConnectionError` → bỏ kết quả dở, `RT._GPU_LOCK.locked() is False` kiểm trước lần gọi sau.)
- [x] Cờ hạn chế và lý do nằm trong Bằng chứng và vết (test), để tầng trên dùng; ticket 13 thêm test "Tra theo địa chỉ vẫn chạy ở chế độ hạn chế". (`trace` thêm hai khoá `degraded`/`degraded_reason`, assert ở cả 3 test dense + test vết của b0; phần "S1 chạy khi dense tắt" để ticket 13 — đã ghi trong envelope giao ticket 13.)
- [x] `ruff check` sạch; test nhắm đích xanh trên Ubuntu. (`ruff check src tests scripts` → `All checks passed!` (kiến trúc sư chạy lại); test chạy trên **Arch/Omarchy** — phiên này không có máy Ubuntu, nhưng test của ticket đều dùng bản giả, dense-tắt, không cần GPU/Qdrant/PG nên chạy được ở cả hai; đây là suy luận, không phải số đo trên Ubuntu.)

## Comments

### Kết quả (w6:p3, 14/10/2026, Ubuntu, không GPU/Qdrant)

- **Ticket 09 đã làm sẵn (không viết lại):** `_step_dense` bọc `try/except` mọi lỗi
  dense rồi ghi `state.degraded_reason`; `search()` bật `Evidence.degraded` +
  `degraded_reason`; test `test_dense_tat_thi_ha_cap_co_co_khong_nem` (b1 → rỗng,
  b2 → giữ nhánh BM25). Hạ cấp theo từng lần gọi **đã đúng sẵn**: chỉ model/client
  nằm trong bộ đệm `_DENSE_BACKEND`, không có kết quả nào được nhớ, nên lần gọi sau
  tự thử lại Qdrant. Ticket 11 không sửa cơ chế đó, chỉ **ghim nó bằng test** và bổ
  sung phần còn thiếu (lý do trong vết, ba nguyên nhân, lỗi nửa chừng).
- **Sửa trong `retriever.py` (2 chỗ nhỏ):** (1) vết có thêm hai khoá `degraded` +
  `degraded_reason` — tầng API đọc thẳng, không phải suy từ `steps["dense"]`;
  (2) lệnh nhập `embed_index` và `_dense_url_collection()` dời vào trong `try` để
  mọi đường lỗi dense (kể cả lỗi nhập) đều hạ cấp. Không thêm trường vào
  `VariantConfig` nên `config_hash` không đổi.
- **Đường thành công không đổi:** thứ tự chunk hybrid với dense giả giữ nguyên
  từng cặp `(chunk_id, rank)` như ticket 09; test ghim đủ 10 cặp.
- **Ba nguyên nhân, một test tham số hoá** `test_ba_nguyen_nhan_dense_loi_deu_ha_cap_sach`
  (`qdrant-ngat` / `model-khong-nap` / `thieu-extra-embed`): dùng bản giả và
  `sys.modules["torch"] = None` (không nạp model thật, không cần GPU hay Qdrant);
  mỗi ca assert đủ `BUDGET` chunk từ BM25, cờ bật, `trace["degraded_reason"]` khớp
  `Evidence.degraded_reason`, và tên lớp lỗi nằm trong lý do.
- **Lỗi nửa chừng + tự phục hồi** `test_dense_loi_nua_chung_ha_cap_sach_roi_tu_phuc_hoi`:
  truy vấn hai phần, phần 1 nhúng xong rồi phần 2 lỗi `ConnectionError`; assert
  `len(chunks) == BUDGET` (kết quả dở dang bị bỏ, BM25 vẫn đủ N),
  `_GPU_LOCK.locked() is False` — kiểm **trước** lần gọi sau để rò khoá là đỏ chứ
  không treo suite — rồi lần gọi sau trả hybrid bình thường với `load_model` chỉ
  được gọi **một lần** (dùng lại backend cũ, thử lại Qdrant).
- **Quyết định:** (a) lý do ở cấp vết, không nhân bản vào `steps["dense"]` — schema
  ổn định cho mọi Biến thể, `b0` là `False`/`None`; (b) giữ `b1` hạ cấp → `chunks == ()`
  (không có bước BM25 để lùi về; thêm BM25 vào `b1` là đổi Biến thể, ngoài ticket);
  (c) `thieu-extra-embed` gieo lỗi bằng `sys.modules["torch"] = None` để không kéo
  model thật trên máy Ubuntu.
- **Ngoài phạm vi (ghi lại, không làm):** `_dense_url_collection()` vẫn trả URL và
  collection cố định; `scripts/eval_retrieval.py` có `--url`/`--collection` nhưng
  chưa nối vào bộ truy hồi — 5 ô của ticket không đòi, để lại cho ticket đo/self-host.
- **Chưa kiểm bằng nguồn thật:** Qdrant và mô hình nhúng thật chỉ đi qua bản giả
  (đúng spec P3, mục Testing Decisions: test chế độ hạn chế không cần GPU/Qdrant).

### Bằng chứng

```
$ PYTHONPATH=$PWD/src /home/tontide1/coding/vn-traffic-law-bot/.venv/bin/python -m pytest tests/test_retriever.py -q
21 passed in 0.88s
$ PYTHONPATH=$PWD/src /home/tontide1/coding/vn-traffic-law-bot/.venv/bin/python -m pytest tests/test_eval_retrieval.py -k "not integration" -q
24 passed, 1 deselected in 3.09s
$ /home/tontide1/coding/vn-traffic-law-bot/.venv/bin/ruff check src tests scripts
All checks passed!
```

Đối chứng trước/sau: chạy **cùng tệp test mới** với cây `src` lấy từ `git show HEAD`
(bản trước ticket 11) trong cây tạm → 6 test đỏ (`test_vet_…`, 3 ca
`test_ba_nguyen_nhan…`, `test_dense_loi_nua_chung…`, `test_chunk_hybrid…`) với
`KeyError: 'degraded'`; xanh hết sau khi thêm hai khoá vết.
