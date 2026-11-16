# 04: Arm A7 semantic chunking (ngưỡng Q90 đăng ký trước)

**Status:** done
**Blocked by:** 03 (cùng sở hữu `scripts/build_window_artifacts.py`)
**Chạy trên:** Arch (GPU). Chỉ một job nhúng tại một thời điểm.

**What to build:** arm semantic: nhúng từng câu (model corpus, không prefix), cắt khi khoảng cách `1 − cos` **≥ Q90** của phân bố khoảng
cách cặp câu liền kề **trong cùng văn bản**; Q90 lấy bằng hàm phân vị nội suy tuyến tính đã có trong script đo; gom tới 512 token; câu quá
cỡ chia đôi; không header. Dựng artifact + index + eval dev hai ngân sách.

**Tiêu chí:**

- [x] Artifact: không vắt qua `doc_id`, mọi chunk phủ ≥1 provision, `chunk_id` tất định, mọi mảnh ≤ 512 token (trừ ca chia đôi).
- [x] Hàm chọn điểm cắt dùng đúng `_pct(distances, 0.90)`; test trên fixture nhỏ khẳng định hai lần chạy ra cùng kết quả.
- [x] Eval dev `b2` hai ngân sách với `--drop-gold`, mẫu số 255/334/237; ghi `config_hash` + bảng vào Comments.
- [x] Ghi số mảnh phải chia đôi (tỷ lệ cắt giữa từ) để chương trích được.
- [x] Arm cũ không đổi byte (dựng lại A2 so sha256).

## Comments

**Dev run 16/11/2026** (Arch, GTX 1660 SUPER 6 GB; một job nhúng tại một thời điểm). Artifact
`artifacts/p10-strategy/A7` (gitignored), Qdrant `a7` (**1.721 điểm**, `--recreate` trên
collection riêng, không đụng `traffic_law_chunks`), corpus `2026-10-08@bfc575b04422`, sha256
`provisions.jsonl` = `ce1e0f43…d494`. Lệnh: `artifacts/p10-strategy/A7/chay.sh`, log
`artifacts/p10-strategy/A7/run.log`, kết quả `A7-n10.json` / `A7-eq.json`.
GPU lúc chạy: 1.210 MiB của container API (đang phục vụ) + 75 MiB của trình duyệt — không có
job nhúng nào khác. Nhúng câu: **827 s** (batch 8), index: 615 s, `peak_vram_mb` 1.554,9.

**Bước nhúng** (`scripts/build_semantic_boundaries.py`, mới): 28 văn bản, **9.795 câu**,
**9.767 khoảng cách** cặp câu liền kề (28 cặp bị bỏ đúng bằng số văn bản ⇒ không cặp nào vắt
qua `doc_id`), **Q0,90 = 0,892296** (`retrieval.eval.percentile`, nội suy tuyến tính), cắt
**977** cặp (0,1000 — đúng định nghĩa phân vị), tối đa **1.005** đoạn. 1 câu vượt 2.046 token
bị model cắt cụt khi nhúng (2.131 token thật) — ghi ở `run.log`, không ảnh hưởng ranh giới cắt.

**Artifact A7** (`report.json`): **1.721 chunk**; token median 314, p90 473, p99 498,
**max 510** (0 chunk > 512); `header` rỗng toàn bộ; `chunk_id` tất định, không trùng;
mọi chunk phủ ≥ 1 provision và mọi span cùng `doc_id`; `cat_provision` 0,9326,
`missing_lead_in` 0,3794, `money_kept` **368/607** (0,6063).

**Số mảnh phải chia đôi** (`_halve`, ADR-0033 B4): **35 câu** vượt 512 token ⇒ **76 mảnh**
(34 câu → 2 mảnh, 1 câu → 8 mảnh); **25/41** ranh giới của các mảnh
đó rơi **giữa từ** (`mid_word_ratio` **0,6098**); tính trên toàn bộ 1.693 ranh giới chunk của
A7 thì tỷ lệ cắt giữa từ là **25/1.693 = 0,0148** — đây là con số chương trích nên dùng.

**Dev 255 câu / 334 gold tuple / 237 provision** (`--drop-gold devset-v1-llm-addr:4
151/2024/NĐ-CP:Điều25.Khoản1`; `excluded_unretrievable` = 0), biến thể `b2`:

| ngân sách | k | R@k | MRR | nDCG@10 | config_hash |
|---|---:|---:|---:|---:|---|
| **N = 10 chunk** | 5, 10 | R@5 **0,3588** / R@10 **0,4647** | 0,3120 | 0,3417 | `N=10 hash=da7cd78817744376` |
| **equal-token** (~2.000 token; p50 314 ⇒ k = max(5, ⌊2000/314⌋) = 6) | 6 | **0,3922** | 0,3026 | 0,3175 | `N=6 hash=100309e5f7ba8a86` |

Câu không trúng gold nào: 127 (N=10) / 145 (equal-token). Mốc tham chiếu đã công bố (không phải
so cặp — họ Holm 66 cặp chờ `scripts/pairwise_matrix.py`): A0 R@5 0,3725 / R@10 0,4667 /
MRR 0,3149 / nDCG@10 0,3402; A6 R@5 0,3725 / R@10 0,4431 / MRR 0,2836 / nDCG@10 0,3222.

**Arm cũ không đổi byte**: dựng lại bằng code mới rồi so sha256 với artifact đã commit —
A2 `1d190c61…1858` (**trùng addendum B12**), A4 `47b53241…0af1`, A5 `3fbd2c50…305f`,
A6 `95c88770…7f0f`, cả bốn **identical**. A7 `0ea6bf05…3861`; dựng lại lần hai ra **cùng
sha256** và `report.json` byte-identical (tất định ở bước cắt + gom).

Ghi chú kỹ thuật đã chốt trong mã:

- Ranh giới câu dùng **đúng** `_semantic_sentences` (tách ra từ `_sentence_spans` của A6,
  cùng luật `chunker.sentence_pieces`) — `scripts/build_semantic_boundaries.py` nạp lại module
  dựng chunk nên bước nhúng và bước cắt không thể lệch luật câu.
- `percentile` chuyển từ `scripts/eval_retrieval.py:_pct` sang `retrieval/eval.py` (hàm thuần,
  một định nghĩa); `_pct` giữ nguyên tên và hành vi, giờ gọi lại hàm đó.
- **Bug đã bắt được trước khi commit**: bản đầu gom **cả văn bản** rồi mới `_pack` ⇒ điểm cắt
  Q90 thành vô nghĩa và `chunks.jsonl` ra **byte-identical với A6**. Test canh đúng chỗ đó:
  **mỗi điểm cắt của Q90 phải là một ranh giới chunk**. Mutation (bỏ tách theo đoạn) làm test
  đỏ, hoàn nguyên thì xanh.
- Ngưỡng Q90 là hằng số `SEMANTIC_Q` trong script, **không** có cờ CLI (đổi ngưỡng là arm khác,
  phải đăng ký mới — ADR-0033 §Hệ quả).
- `--semantic <sentences.jsonl>` là đầu vào bắt buộc của `--arm A7`; thiếu ⇒ abort rõ ràng.
  `read_semantic` abort khi `len(distances) != len(spans) - 1` (dấu hiệu có cặp vắt qua văn bản).
- Batch nhúng 8 chứ không 32/64: câu dài nhất 2.133 token, `encode` gom câu cùng độ dài vào
  một batch nên batch 64 đệm tới 2.048 token/câu và **nổ VRAM** trên GPU 6 GB (đã xảy ra thật).
