# 03: Arm A8 parent-child — xếp hạng theo cha, cờ `--depth`

**Status:** done
**Blocked by:** None - can start immediately
**Chạy trên:** Arch (GPU). **Chỉ một job nhúng trên máy tại một thời điểm** (GTX 1660 SUPER 6 GB).

**What to build:** arm parent-child: con là lá provision mang liên kết cha (Khoản) + gốc (Điều); con ≤ 768 token tính cả header như A0;
con quá cỡ tách theo luật chunker, mọi mảnh giữ liên kết. Cờ `--depth` thêm vào **`scripts/eval_retrieval.py`** (mặc định `max(k)`),
**không** sửa `retriever.py`; A8 chạy `--depth 40`, khử trùng parent theo hạng chunk tốt nhất ở tầng đo, cắt metric ở 10 parent. In **phân bố số
parent thực có** sau khử trùng. A8 không so ở ngân sách 10 chunk. Ticket này **sở hữu** `scripts/build_window_artifacts.py` (mọi thay đổi
`ARMS`/`_strategy_spans` của các arm khác phải chờ ticket này merge).

**Tiêu chí:**

- [x] Artifact A8: mọi chunk có `parent_id` + `root_id`; trần 768 token tính cả header; `chunk_id` tất định; artifact arm cũ không đổi byte.
- [x] Fixture **40 chunk thuộc ≥10 parent khác nhau** ⇒ lấy được 10 parent, thứ tự theo hạng chunk tốt nhất; in phân bố parent.
- [x] `--depth 40` chạy được mà không đổi `--k`; `--depth` mặc định `max(k)` giữ nguyên hành vi cũ (test khẳng định).
- [x] Chạy dev (255 câu / 334 / 237, `--drop-gold`) ⇒ bảng + phân bố trong Comments, kèm `config_hash`.
- [x] Không so cặp ở ticket này (chờ 01).

## Comments

## Comments

**Dev run 16/11/2026** (Arch, GTX 1660 SUPER 6 GB; một job nhúng tại một thời điểm). Artifact
`artifacts/p10-strategy/A8` (gitignored), Qdrant `a8` (7.129 điểm), corpus `2026-10-08@bfc575b04422`,
sha256 `provisions.jsonl` = `ce1e0f43…d494`; lệnh: `artifacts/p10-strategy/chay.sh`, log
`artifacts/p10-strategy/run.log`, kết quả `A8-parent10.json` / `A8-eq.json`.
Nhúng: 1.205 s, `peak_vram_mb` 1.714,2. GPU lúc chạy có 1.208 MiB của API container
(đang phục vụ) — không có job nhúng nào khác.

**Artifact A8** (`report.json`): 7.129 chunk / 3.600 parent; token max 763 (≤ 768 **cả header**),
median 110, p90 193; lá/parent p50 = 1, p90 = 4, max = 19; `parent_coverage` = `root_coverage`
= 1,0000; 7 mảnh tách (3 lá quá cỡ: `236/2026/NĐ-CP:Điều13`, `105/2026/TT-BCA:Điều2`,
`62/2026/TT-BCA:Điều6.Khoản1` ⇒ **đã đổi** so với A0 vì trần con là 768 chứ không phải 512);
43 đuôi (`part="tail"`, đoạn kết của cha — A0 chỉ sinh 14 vì A0 không tách mọi cha);
`missing_lead_in` 0,0000; `money_kept` 607/607; `cat_provision` 0,0248 (chunk chạm một phần
Điều/Khoản — đơn vị đo là lá). A4/A5/A6 dựng lại bằng code mới vẫn ra đúng **943/1068/1156**
chunk ⇒ arm cũ không đổi (test `test_arm_cat_cu_khong_doi_so_chunk`).

**Dev 255 câu / 334 gold tuple / 237 provision** (`--drop-gold devset-v1-llm-addr:4
151/2024/NĐ-CP:Điều25.Khoản1`; `excluded_unretrievable` = 0), biến thể `b2`,
`--depth 40 --rank-by parent`:

| ngân sách | k | R@k | MRR | nDCG@10 | config_hash |
|---|---:|---:|---:|---:|---|
| **10 parent** (chính) | 5, 10 | R@5 **0,3510** / R@10 **0,4353** | 0,3095 | 0,3210 | `N=40 hash=261986345de288a6` |
| equal-token trên text parent (~2.000 token; p50 parent = 77 ⇒ k = 25) | 25 | **0,5647** | 0,3095 | 0,3210 | `N=40 hash=261986345de288a6` |

**Phân bố parent thực có sau khử trùng** (trên 40 chunk truy hồi): n = 255, min **14**,
p50 **31**, p90 **37**, max **40**; **255/255 câu đạt ≥ 10 parent** ⇒ ngân sách "10 parent"
không bị chặn bởi độ sâu 40 (B2 đúng: depth 40 là đủ).
Histogram: `{14: 3, 17: 2, 18: 3, 19: 2, 20: 6, 21: 2, 22: 8, 23: 11, 24: 8, 25: 5, 26: 9,
27: 9, 28: 18, 29: 22, 30: 14, 31: 21, 32: 15, 33: 25, 34: 18, 35: 18, 36: 9, 37: 11, 38: 13,
39: 2, 40: 1}`.

Đọc số (không so cặp — chờ ticket 01): hai ngân sách của A8 **không cùng cỡ token** với
ngân sách 10 chunk của các arm khác — 10 parent × p50 77 token ≈ **770 token**, còn 10 chunk
A0 × p50 164 ≈ 1.640 token; vì vậy dòng equal-token (k = 25 parent ≈ 1.925 token) mới là
dòng đọc được cạnh các arm khác. Δ của A8 trộn **hai** hiệu ứng (ranh giới cắt + đơn vị xếp
hạng), đúng như §Hệ quả của ADR-0033. Mốc tham chiếu đã công bố của A0 (không phải so cặp):
R@5 0,3725 / R@10 0,4667 / MRR 0,3149 / nDCG@10 0,3402.

Ghi chú kỹ thuật đã chốt trong mã:

- `--depth N` (mặc định `max(k)`) chỉ đổi **độ sâu truy hồi**; `--rank-by parent` mới đổi
  **đơn vị xếp hạng** (k đếm parent). Không có cờ nào ⇒ stdout/tệp `--out` y hệt trước.
- `group_by_parent` (`retrieval/eval.py`): parent lấy hạng của con tốt nhất, độ phủ các con
  **cộng dồn** (span các con trong một parent rời nhau nên đây là hợp chính xác, không xấp xỉ).
- Guard mẫu số theo parent (`indexed_provisions(..., rank_by="parent")`): hợp độ phủ của các
  con **và** tính `parent_id`/`root_id` là có trong index (chữ của chúng nằm trong header của
  con). Nếu không, 3 lá bị tách (mỗi mảnh < 0,5 phủ) và 1 Khoản bị bãi bỏ sẽ bị đẩy khỏi mẫu
  số ⇒ A8 ra 254/332/236, lệch mẫu số chung mà addendum B1 cấm.
