# HANDOFF — 05/11/2026 (sáng) — P6-04/P6-05 xong: bảng RQ4 dev + gold; P7 mở rồi đóng A4

Phiên trước: `git show 383bd87:HANDOFF.md` (bản 04/11 tối) hoặc `git show 9c3786e:HANDOFF.md` (bản 01/11).
Đọc `AGENTS.md` trước. Máy hiện tại: **Arch (Omarchy)** ⇒ được chạy workload nặng (index/eval dense).

## 0. Trạng thái git

`main` = **`3958758`**, `origin/main` = `c1e3a4b`, **18 commit chưa push**. Tree sạch, trừ
` M .scratch/p4-answer-product/issues/15-rq2-rj-rerank-variant.md` — dirty từ **agent phiên khác**, không phải của phiên này:
không commit, không revert.

7 commit của phiên này:

| sha | nội dung |
|---|---|
| `af87a7a` | `docs(p7)`: spec + `TRUTH.md` (kiểm chứng paper StrucChunk) + 4 ticket; chốt chỉ 02+03, A4 đóng |
| `855f842` | `docs(adr)`: addendum ADR-0013 — phép so nhiều arm phải cùng mẫu số (chỉ bảng RQ4) |
| `5b6a03f` | `feat(eval)`: cờ `--drop-gold <qid> <provision_id>` (2 tham số, áp sau `scored_golds`) |
| `f1be5fa` | `feat(eval)`: in cổng dense (hạ cấp + ứng viên) + `scripts/compare_arms.py` |
| `f60b3a2` | `docs(p6)`: bảng RQ4 đầu tiên — 5 arm × 2 ngân sách, mẫu số 255/334/237 |
| `74cc791` | `docs(p6)`: **đăng ký trước** lượt gold P6-05 — mẫu số 95/130/118 (commit trước khi chạy) |
| `3958758` | `docs(p6)`: lượt gold P6-05 + sửa ô Bảng 2/A3 (QA bắt) |

## 1. Đã xong trong phiên này (đừng làm lại)

- **P6-04 `done`** — index 4 collection (`a1/a2/a3/a3b`, A0 dùng lại `traffic_law_chunks`), chạy `b2` × 5 arm × 2 ngân sách.
  Số + lệnh + `config_hash` ở `.scratch/p6-measurement/issues/04-dev-ablation-5-arms.md` mục
  `### 04/11/2026 — Lượt đo RQ4 đầu tiên`. Cổng 1 (A0 khớp `artifacts/p6-pool/b2-pool20.json` **từng bit**) và cổng 2 (ADR-0019,
  A3 qua) đều đã qua; QA độc lập bằng 3 nguồn (dev, tester, SA) trùng khít.
- **P6-05 `done`** — gold một lượt cho 5 arm; mẫu số chung **95 câu / 130 gold tuple / 118 provision**; A0 khớp `artifacts/
  p3-ablation/gold-100.json` **từng bit** (475/475 ô). Bảng + kết luận ở ticket 05 §Comments.
- **`--drop-gold`** (ADR-0013 addendum 04/11/2026): dạng **2 tham số** vì cả `qid` lẫn `provision_id` đều chứa `:`; là **no-op
  với A0** (bất biến: nếu A0 đổi khi bật cờ ⇒ bug), chỉ có tác dụng với A1–A3b.
- **P7 mở rồi chốt phạm vi** (`.scratch/p7-crossref-augment/`): `TRUTH.md` kiểm chứng paper arXiv 2610.26313v1 + repo
  `SinghSuryaDeep/legal-rag-strucchunk-1` HEAD `a4d2e21`. **A4 (nhồi `ref_text` vào input embed) đóng `wontfix`**, ticket 01
  cũng `wontfix`; còn **P7-02** (`scripts/crossref_metrics.py`) và **P7-03** (`--group`), cả hai không GPU, 03 phải sau P6-04
  (đã hết chặn). 20 quyết định ở `spec.md §9`.
- **`PLAN.md`**: thêm dòng P7, cập nhật trạng thái P6, sửa thứ tự cờ của lệnh `embed_index`.

## 2. Việc tiếp, theo thứ tự

1. **P4-15** (`rj`/`b2rj` trong `retriever.VARIANTS`, ADR-0026) — code, không tốn tiền. Đây là đường găng còn lại.
   → **P6-07** lưới RJ (pool 20/50/100): **≈ $0,67, phải xin chủ dự án duyệt trước khi chạy.** Số dư OpenRouter ≈ $2,95 là số
   handoff cũ, **chưa ai tự kiểm**.
2. **P6-09** bảng 8 nhóm tiêu chí (cần số của 04/05/07).
3. **P7-02** (`crossref_metrics.py`: 3 cột `phủ@tautology`/`@200`/`@full` + bảng trần cấu trúc trên dev **và** gold-100 + tự sinh
   60 cặp phân tầng cho tester đọc) → **P7-03** (`--group`, nhóm `ref`/`plain`).
4. **Chương RQ4** (gồm mục "so với StrucChunk"), **chương RQ1/RQ2** (chờ chủ dự án grill câu chữ; hàng RJ của RQ2 còn thiếu).
5. **P5-01** nguồn LLM + hạn mức demo — việc của chủ dự án.
6. 18 commit chưa push — **chỉ push khi chủ dự án bảo**.

## 3. Bẫy đã gặp / đã kiểm trong phiên này

- **`embed_index`: `--artifacts`/`--collection`/`--url`/`--device` là cờ TOÀN CỤC**, phải đứng **trước** subcommand `index`.
  Ticket/PLAN cũ ghi sau ⇒ argparse nổ. Đã sửa tài liệu.
- **`money_kept` của arm cửa sổ chỉ đúng khi dùng `_diagnose_windows`** (hoặc đọc `artifacts/p6-window/report.json`). Gọi
  `_diagnose_a0` cho A3 cho ra 267/607 — trông như số bịa nhưng là dùng sai hàm (A0 giả định chunk thuộc đúng một provision).
- **Đăng ký trước phải commit TRƯỚC lượt đo** (`74cc791` rồi mới chạy gold). Không được sửa sau khi có số.
- **Ngân sách equal-token**: `k_arm = max(5, 2000 // p50 n_tokens)` = **A0 12, A1 7, A2 5, A3 5, A3b 5**; truyền `--k <k_arm>`
  vì `eval_retrieval.py:521` đặt `budget = depth = max(ks)`. A2/A3b có p50 = 512 đúng trần ⇒ "equal-token" của chúng là Recall@5.
- **Đọc RQ4 phải đọc cả hai ngân sách**: ở N=10 A3 hơn A0 +15,5 điểm (dev) nhưng ở equal-token Δ ≈ 0 ⇒ lợi thế Recall là
  **ngân sách token** (10 chunk A3 ≈ 5.850 token vs ≈1.640 của A0), không phải ranh giới cắt. Cái còn lại là MRR/nDCG.
- **Gold có CI rộng ~2,4×** vì chỉ 95 câu: gold **không phủ định** kết quả dev, chỉ không đủ lực xác nhận ΔR@10; R@5 thì xác nhận.
- **Đừng viết CI bằng trí nhớ** — SA suýt ghi sai CI của A2/A3b trong ticket 05; luôn chạy `paired_bootstrap` rồi mới dán số.
- `artifacts/p6-window/report.json` là **nguồn duy nhất** của `money_kept` (không nằm trong JSON eval).
- Số **624/3.190** chunk-có-tham-chiếu trong spec P7 cũ **không tái lập được**; số đúng là **569** (strict) / 570.

## 4. Tệp quan trọng (đừng đọc lại cả repo)

- `.scratch/p6-measurement/issues/{01..09}*.md` — 04 và 05 là hai ticket có **bảng số + Comments** của phiên này; 07 (RJ, chờ
  tiền), 09 (bảng 8 nhóm).
- `docs/adr/0013-gold-hit-same-branch.md` (+ addendum 04/11), `0029` (+2 addendum), `0018`, `0019`, `0012`, `0021`, `0026`.
- `.scratch/p7-crossref-augment/{spec.md,TRUTH.md,issues/}` — spec §9 = 20 quyết định; TRUTH = verdict từng khẳng định của paper.
- `scripts/eval_retrieval.py` (`--drop-gold`, dòng in cổng dense), `scripts/compare_arms.py` (paired bootstrap giữa các arm),
  `scripts/build_window_artifacts.py`, `scripts/build_a1_artifact.py`.
- `artifacts/p6-rq4/` (20 tệp dev+gold, **gitignored**, 1,3 MB), `artifacts/p6-window/report.json`, `artifacts/p6-a1/`,
  `artifacts/p6-pool/`, `docs/corpus/artifacts/` — gitignored; dựng lại được bằng script (63 s cho window+A1).
- `PLAN.md` (dòng P6/P7), `MEMORY.md`.

## 5. Vận hành

- Qdrant: container `traffic_law_chunks`; nay có **5 collection**: `traffic_law_chunks` (A0, 3.190 điểm) + `a1` (1.676) /
  `a2` (1.051) / `a3` (1.051) / `a3b` (1.290). **Không** `docker compose down -v` (mất 51 phút index lại).
- GPU GTX 1660 SUPER 6 GB, **không tensor core**: index 4 arm = **51 phút**; mỗi lượt eval `b2` 44–57 s (255 câu).
- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a` rồi in masked. Worktree mới phải `uv sync --all-extras` (không thì
  dense hạ cấp im lặng) — kiểm bằng dòng `dense: hạ cấp 0/N câu` mà harness in ra.
- RQ4 **không đụng PG**; không chạy hai job GPU cùng lúc (một tiến trình embed là cả GPU).

## 6. Đội agent (Herdr)

`herdr agent list` là nguồn đúng. Tên agent **reset** khi tiến trình trong pane bị thay ⇒ phải `herdr agent rename` lại.

| pane | kind | name | vai |
|---|---|---|---|
| `w5:p1` | pi | `sa` | kiến trúc sư: quyết định, giao việc, kiểm lần ba, commit |
| `w5:p2` | pi | `tester` | QA độc lập (không tự sửa code) |
| `w5:p3` | pi | `dev` | implement + chạy đo |
| `w5:p6` | pi | `paper` | đã xong việc đọc paper (giữ để hỏi lại), cwd `/tmp/p7-paper` |

Quy ước chạy (giữ tiếp): SA viết envelope → dev implement/đo, **không commit** → tester QA độc lập → SA kiểm lần ba → SA commit.
Envelope mẫu: `/tmp/orch-p6-04.txt`, `/tmp/orch-p6-05.txt`, `/tmp/orch-drop-gold.txt`, `/tmp/orch-tester-baseline.txt`.
Bằng chứng QA của tester: `/tmp/p6-rq4-check/` (check.py, gold-check.py, compare-dev-table.py, gold-report.md).

## 7. Skill nên gọi

| Việc | Skill |
|---|---|
| Giao việc / đọc / nhận report từ agent pane khác | `herdr-orch` |
| Viết/sửa test cho harness đo | `test-audit` |
| Review diff trước khi chốt số | `code-review` hoặc `ponytail-review` |
| Sửa ADR / chốt câu chữ chương | `domain-modeling`, `grilling` |
| Tách bước còn lại thành ticket con | `to-issues` |
| Số lạ, nghi dense hạ cấp, lưới ra kết quả không tin | `diagnose` |
| Chuyển phiên | `handoff` |

## 8. Không có trong file này (theo chủ ý)

Số chi tiết, bảng ablation, lý do từng quyết định: nằm trong ticket 04/05, `spec.md §9`, `TRUTH.md`, ADR và git history. Không có
secret.

## 9. Ghi thêm 06/11/2026 — TODO.md + Human-in-loop (chủ dự án yêu cầu note để grill lại)

Định nghĩa **"xong RQ" = có số + bảng trong ticket** (chủ dự án chốt); chương viết **sau freeze** như `PLAN.md:3`.
Thứ tự đầu việc ngắn hạn nay nằm ở **`TODO.md`** (không phải file này): Khối 1 (RQ2 trục thời gian) → Khối 2 (hàng RJ) →
Khối 3 (P7/tầng) → Khối 4 (chương, sau freeze). `PLAN.md:4` đã sửa để hết câu "không có file TODO.md riêng".

Trạng thái theo định nghĩa mới: **RQ1 xong**, **RQ3 xong**, **RQ4 xong** (còn K3-3 phân tích tầng), **RQ2 chưa** — RQ duy nhất
còn chặn, gồm K1 (đường cong `--rerank-candidates`) và K2 (hàng RJ).

**Chờ human-in-loop (grill lại với chủ dự án, chưa được tự quyết):**

1. **Số dư OpenRouter**: chủ dự án nói > $2,5 ngày 06/11/2026; agent **chưa tự kiểm** (không đọc `.env`, không gọi API).
   P6-07 đã được duyệt ≈ $0,67 trên cơ sở số đó.
2. **Dòng S3b "nón bảo hiểm → mũ bảo hiểm"** trong `docs/corpus/query_normalization.toml` vẫn chưa duyệt; nó đổi câu chữ mục S3b
   của chương RQ1 và/hoặc cần thêm câu vào dev set.
3. **Push 19 commit** trên `main` (cộng việc chưa commit của phiên này) — chỉ push khi có lệnh.
4. **Purge `reference/`** (91 MB, có chuỗi giống key) trước khi public repo.
5. **Kiểm chứng độc lập P3-18** vẫn chưa ai làm (`p3-retrieval-seam/issues/18-…md:18`).
6. **Trigger cần quyết mới**: nếu lưới K1 cho thấy trục thời gian không dùng được (vd. độ trễ không đổi giữa các pool như
   ticket 06), phải chốt lại cách phát biểu vế "/100 ms" của RQ2 — agent không tự đổi đăng ký trước.
7. **Định nghĩa xong RQ** dựa trên mốc freeze 20/11/2026; nếu freeze dời thì chương RQ2/RQ4 vẫn treo tới sau freeze.

**Đang chạy lúc ghi:** dev (w5:p3) làm **K1-1** = ticket `.scratch/p6-measurement/issues/10-rerank-candidates-curve.md`
(đăng ký trước, không chạy). Agent đã đổi tên lại: `w5:p3` = `dev`, `w5:p2` = `reviewer`.

### K1-1 — ba câu human-in-loop đã chốt 06/11/2026

1. **Giữ lưới 6 điểm** `{b2r1, b2r2} × {10, 20, 50}`, chạy qua đêm (`nohup`), ước ≈6,3 h chạy / ≈7,5 h wall-clock. **Không**
   cắt `rc=50` — nó là đầu mút bão hoà, trả lời đúng câu "chấm thêm có mua được Recall không".
2. **Giữ nhãn `{10, 20, 50}`** nhưng bảng RQ2 phải ghi rõ `rc=50` = **"rerank hết ứng viên hiện có"** (≤ ~40/câu một phần với
   pool 20/nguồn), **không** được viết là "50 ứng viên".
3. **Δ nằm trong nhiễu ở cả hai phía ⇒ "không đọc được độ dốc" là câu trả lời hợp lệ** cho RQ2 (cùng mẫu P6-08 TTFT), kèm
   giá p50 bằng số. Không chạy thêm lưới để "cứu" kết quả.

**Trạng thái K1-1:** ticket do dev viết (`.scratch/p6-measurement/issues/10-rerank-candidates-curve.md`, `ready-for-human`,
chưa commit, chưa chạy lượt nào). SA đã tự kiểm lần ba: 6 `config_hash` **tái lập đúng từng giá trị**, hai hash `rc=20` trùng
hash đã chạy ở ticket 06; cơ chế `retriever.py:529` (`group[:rerank_pool]`) + `_merge_by_quota` (`:295-322`, không cắt về N)
đúng như ticket nói; `--out` (`scripts/eval_retrieval.py:568-588`) **không** lưu `steps` nên "không đếm được số cặp đã chấm" là
nợ thật, không phải bỏ sót. Reviewer đang QA độc lập; ba quyết định trên sẽ được dev ghi vào ticket **trước** khi commit.

### K1-1 — QA của reviewer (06/11/2026): 8 PASS / 1 FAIL, đã xác nhận reviewer đúng

Báo cáo đầy đủ: `/tmp/p6-10-review.md` (299 dòng). Reviewer **không** sửa gì, không chạy lưới.

- **Lỗi thật, SA tự tính lại xác nhận:** câu "p50 +1,1 % ở `b2`; hai hàng rerank còn *giảm* 1–2 %" ở ticket 06 (và ticket 10 chép
  lại) là **sai**. Số đúng (p50, `pct` của `artifacts/p6-pool/phan-tich.py`, 255 câu): `b2` **+1,6 % / +3,5 %**; `b2r1`
  **−1,5 % / −1,4 %**; `b2r2` **+0,3 % / +0,2 %** (tăng). Mean giảm nhiều hơn (b2 −5,1 %, b2r1 −9,5 %, b2r2 −0,6 %).
  **Kết luận của ticket 06 không đổi** (`|Δp50| ≤ 3,5 %` ⇒ độ trễ gần như không đổi ⇒ ΔRecall/100 ms không tính được ở trục
  `--pool`), nên không mở lại ticket 06 — chỉ thêm mục đính chính có ngày.
- **Lỗi đăng ký trước đã chặn:** thiếu ngưỡng cho kịch bản "`p50(rc=50) ≈ p50(rc=20)` ⇒ trần là pool" (chữ "≈" vô nghĩa ⇒ người
  viết Comments buộc tự đặt ngưỡng **sau** khi thấy số). Nay chốt: `|Δp50| < 100 ms` ⇒ không in độ dốc; nếu đồng thời là cặp
  `rc=50` ⇒ thêm nhãn `trần là pool`; thứ tự ưu tiên `trần là pool` → `độ trễ không tách được` → `trong nhiễu` → mới in số.
- **Mâu thuẫn nội bộ:** mục 2 đòi ghi cột `$/1.000 câu` nhưng Bảng 1 không có cột đó ⇒ nay thêm cột (giá trị 0).
- **Thiếu bằng chứng bền:** phải giữ `artifacts/p6-curve/chay.sh` + `run.log` và dán mốc đầu/cuối mỗi lượt vào Comments
  (`artifacts/` gitignored ⇒ bảng Comments là bằng chứng duy nhất).
- **Lệch với TODO.md:** `TODO.md:34` ghi "p50/p95 bước rerank", ticket đăng ký "cả lượt truy hồi". Quyết: giữ **cả lượt** (chỉ số
  có sẵn; rerank chiếm ~99 % p50), SA đã sửa `TODO.md:34`, ticket chỉ thêm một dòng ghi chú khác biệt.
- **Ba câu human-in-loop của K1-1 đã chốt** (mục trên) và sẽ được ghi thành tiêu chí trong ticket, **trước** khi commit.

**Còn treo cho lần grill sau:** ước 551 ms/ứng viên được reviewer xác nhận là **cận trên** (số cặp/câu ≥ 20), nhưng chưa định
lượng được vì `--out` không lưu `steps.rerank.candidates`; tỷ lệ câu nhiều phần cũng chưa đo — cả hai vẫn là nợ của ticket 10.
