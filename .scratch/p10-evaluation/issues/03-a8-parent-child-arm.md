# 03: Arm A8 parent-child — xếp hạng theo cha, cờ `--depth`

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** Arch (GPU). **Chỉ một job nhúng trên máy tại một thời điểm** (GTX 1660 SUPER 6 GB).

**What to build:** arm parent-child: con là lá provision mang liên kết cha (Khoản) + gốc (Điều); con ≤ 768 token tính cả header như A0;
con quá cỡ tách theo luật chunker, mọi mảnh giữ liên kết. Cờ `--depth` thêm vào **`scripts/eval_retrieval.py`** (mặc định `max(k)`),
**không** sửa `retriever.py`; A8 chạy `--depth 40`, khử trùng parent theo hạng chunk tốt nhất ở tầng đo, cắt metric ở 10 parent. In **phân bố số
parent thực có** sau khử trùng. A8 không so ở ngân sách 10 chunk. Ticket này **sở hữu** `scripts/build_window_artifacts.py` (mọi thay đổi
`ARMS`/`_strategy_spans` của các arm khác phải chờ ticket này merge).

**Tiêu chí:**

- [ ] Artifact A8: mọi chunk có `parent_id` + `root_id`; trần 768 token tính cả header; `chunk_id` tất định; artifact arm cũ không đổi byte.
- [ ] Fixture **40 chunk thuộc ≥10 parent khác nhau** ⇒ lấy được 10 parent, thứ tự theo hạng chunk tốt nhất; in phân bố parent.
- [ ] `--depth 40` chạy được mà không đổi `--k`; `--depth` mặc định `max(k)` giữ nguyên hành vi cũ (test khẳng định).
- [ ] Chạy dev (255 câu / 334 / 237, `--drop-gold`) ⇒ bảng + phân bố trong Comments, kèm `config_hash`.
- [ ] Không so cặp ở ticket này (chờ 01).

## Comments
