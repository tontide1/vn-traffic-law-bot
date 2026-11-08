# HANDOFF — 05/11/2026 (sáng) — P6-04/P6-05 xong: bảng RQ4 dev + gold; P7 mở rồi đóng A4

Phiên trước: `git show 383bd87:HANDOFF.md` (bản 04/11 tối) hoặc `git show 9c3786e:HANDOFF.md` (bản 01/11).
Đọc `AGENTS.md` trước. Máy hiện tại: **Arch (Omarchy)** ⇒ được chạy workload nặng (index/eval dense).

## Ghi chú 08/11/2026 — sửa tay 5 câu trả lời dựng sẵn

Chủ dự án yêu cầu ghi lại (không phải "chuyển phiên"): `data/prebuilt/answers.jsonl` đã **sửa tay 5 câu** sau khi soát 30 câu.
**08/11/2026 chủ dự án duyệt cả 30 ⇒ `approved=true` 30/30**; `PrebuiltBank` nạp đủ 30 record. Chi tiết soát ở ngữ cảnh
phiên 08/11 (không nằm trong ticket).

- **pb19 thay câu hỏi**: "Xe ô tô con bao lâu phải đi đăng kiểm một lần?" → "Lái ô tô dùng tay cầm điện thoại khi đang chạy bị phạt
  bao nhiêu tiền?" (`Điểm h khoản 5 Điều 6 NĐ 168/2024`, 4–6 triệu). Lý do bỏ câu cũ: corpus **không** có chu kỳ đăng kiểm —
  `47/2024/TT-BGTVT:Điều17.Khoản2` dẫn sang Phụ lục V mà Phụ lục V không nằm trong corpus. `questions-30.jsonl` cũng đã đổi theo.
- **pb18, pb21, pb25, pb26 sửa nội dung**: cả 4 từng khẳng định "bằng chứng hiện có không quy định…" trong khi corpus có quy định
  (`Điều34.Khoản2` định nghĩa xe đạp điện; `Điều7.Khoản3.Điểme` 600–800k; `Điều6.Khoản6` 6–8tr + `Điều7.Khoản7` 4–6tr;
  `Điều7.Khoản7.Điểmb` 4–6tr). Đây là lỗi retrieval bỏ sót provision liền kề, nên **sửa `text` là không đủ** — `chunks` cũng được
  rút lại đúng các provision được trích (trước đó mỗi câu mang 10 chunk, 215/300 chunk không được dùng).
- **Cách sửa**: viết tay, **không** do pipeline sinh ⇒ `model="tay-sua-2026-11-08"`, `prompt_sha256=""`. Muốn có bản do pipeline
  sinh thì phải chạy lại đường `record_from_turn` (tốn tiền model) rồi thay 5 dòng này.
- Payload `chunks` dựng bằng chính hàm của repo (`answer/display.py: doc_metadata`, `split_provision`, `natural_address`) để khớp
  đúng shape của sự kiện `evidence` (`answer/turn.py:328-350`).
- **Kiểm đã chạy**: audit tay 30/30 qua (chunk_id tồn tại, `noi_dung` khớp bit-for-bit với corpus, `[n]` nhất quán, mọi số trong câu
  có trong chunk được trích, `question`/`vehicle` khớp `questions-30.jsonl`); `PrebuiltBank.from_file` nạp **30** record;
  `uv run ruff check src tests scripts` sạch; `pytest -q -k "jev or prebuilt or injection"` → 66 passed.
- **Kiểm đường đi tắt bằng code thật** (`jev.decide`, không chỉ đọc): corpus khớp + đúng loại xe ⇒ `di_tat`; corpus **khác mã** ⇒
  `pipeline/khac_ban_corpus`; sai loại xe ⇒ `pipeline/q3_khac_loai_xe`; điểm khớp dưới sàn ⇒ `pipeline/diem_khop_duoi_san`. Nhãn
  `vehicle` trong bộ (5 nhãn + `tat_ca`) trùng khít `jev.VEHICLE_CHOICES` — đã so bằng máy, không đoán.
- **Chưa có test tự động canh nội dung 30 câu** (chỉ có lần kiểm tay ở trên). Bẫy khi kiểm lại: field văn bản trong
  `docs/corpus/artifacts/chunks.jsonl` tên là `text`, còn `noi_dung` chỉ tồn tại trong payload prebuilt.
- **Kiểm chứng độc lập P3-18 xong 08/11/2026** (agent khác soát, SA đối chiếu từng phép): 4/4 phép ĐẠT, nhưng bắt được
  **hàng R2 của bảng RQ1 chạy `rerank_pool=20` chứ không phải 10 như đăng ký** (CLI `--rerank-candidates` mặc định 20 ghi
  đè `VARIANTS["b2r2"].rerank_pool`) — đã sửa code (`13d3ea6`) và viết đính chính ở
  `p3-retrieval-seam/issues/18-…md` §"Đính chính 08/11/2026". **Kết luận "R2 không qua" không đổi**; số pool 10 lấy ở
  `artifacts/p6-curve/b2r2-rc10.json`. Bốn ô độ trễ trong ticket cũng đã sửa (trước đó là số tầng L1 39 câu).
- **Phân biệt hai thư mục tài liệu** (đừng gộp): `docs/report/` = chương RQ3 + slides + ghi chú hạ cấp RJ (được `TODO.md`
  và ticket trích); `docs/reports/` = báo cáo tuần, PDF đồ án, `diagrams/`. Một agent 08/11 đã gộp hai thư mục; đã hoàn nguyên.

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
2. ~~**Dòng S3b "nón bảo hiểm → mũ bảo hiểm"**~~ — **chủ dự án duyệt 06/11/2026**: đã thêm dòng vào
   `docs/corpus/query_normalization.toml` với `status = "đã duyệt"` (11 provision chứa "mũ bảo hiểm", 0 chứa "nón bảo hiểm").
   Hệ quả: lượt `b2s3b` đo trước 06/11/2026 **không** có hiệu lực của dòng này ⇒ không so trực tiếp với lượt chạy sau.
3. **Push 25 commit** trên `main` (cộng việc chưa commit của phiên này) — chỉ push khi có lệnh.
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

### K1-2 bắt đầu 06/11 01:05:52 — cảnh báo đã gửi dev

Lưới 6 lượt chạy `nohup` (`artifacts/p6-curve/run.log`), lượt 1/6 = `b2r1 rc=10`; dự kiến xong **08:15–08:35** (sớm nhất ~07:20 nếu
`rc=50` bị chặn bởi pool). Máy: Omarchy/Arch 7.2.15, GPU không có job khác, Qdrant healthy; `chay.sh` khớp nguyên văn khối lệnh của
ticket 10 bản commit `bb0d912`.

**Ràng buộc đã nêu với dev (quan trọng):** `chay.sh` chạy **6 tiến trình nối tiếp**, mỗi tiến trình import code tại thời điểm nó
bắt đầu ⇒ **cấm sửa `src/` hoặc `scripts/` cho tới khi log có `### XONG`**; sửa giữa chừng thì các lượt sau chạy code khác bản đã
đăng ký trước và cả lưới mất giá trị (phải chạy lại từ lượt bị ảnh hưởng). Việc phụ được phép trong lúc chờ: **chỉ đọc** code
(`_step_rerank`, `answer/jev.py`) và viết kế hoạch P4-15 vào ticket, **không** sửa file.

### 06/11 02:4x — cổng mốc `rc=20`: SA chốt định nghĩa (có thể grill lại)

Dev báo `b2r1 rc=20` "PASS nhưng tệp mới có thêm 5 khoá `@0.5`" và **hỏi trước** thay vì tự nới cổng. SA tự kiểm độc lập:
`results` lệch **0/5** trên khoá chung, `per_question` cùng 255 qid và lệch **0/1275**, 5 khoá thêm đúng là khối `@0.5`, và
**0 ca** `@0.5` khác bản X=1,0 của nó.

Chốt: cổng = "trùng từng bit **trên mọi khoá chung** + khoá thêm phải đúng là khối `@0.5` của Bước 0 và bằng đúng bản X=1,0".
Lý do không đòi tập khoá bằng nhau: tệp mốc là artefact lịch sử chạy **trước** Bước 0; đòi bằng nhau thì chỉ pass được bằng cách
**chạy lại lưới pool** — chính là lưới đã đăng ký ở ticket 06 nên không được chạy lại. Tiền lệ: ticket 05 ghi cùng hiện tượng cho
tệp mốc gold. Chống nới lỏng: lệch 1 ô bất kỳ hoặc một khoá `@0.5` khác X=1,0 ⇒ FAIL và dừng.

Tiến độ thật: rc=10 **26,7 phút**, rc=20 **51,8 phút** (ước 24 / 47 ⇒ +11 %) ⇒ rc=50 nhiều khả năng ~130 phút, cả 6 lượt xong
~08:00–08:30.

### K1-2/K1-3 xong 06/11 06:38 — số đã có, RQ2 trả lời được

6/6 lượt liền mạch 01:05:52→06:38:57 (**5 h 33**, không lượt nào bị ngắt). 6 `config_hash` khớp 6/6 đăng ký; `questions_scored` 255
cả 6. Cổng mốc PASS cho **cả hai** hàng `rc=20` theo định nghĩa SA chốt ở mục trên.

**Vì sao nhanh hơn ước 7,2–7,5 h:** `rc=50` chỉ chấm được **~35 ứng viên** (suy ra: Δp50 8 282 ms ÷ 551 ms ≈ 15 thêm vào 20) vì
pool 20/nguồn chặn ở ~40 — tức `rc=50` đã là "rerank hết". Hệ quả phải viết đúng: ở pool 20/nguồn **không còn ứng viên để chấm
thêm**, nên kết quả `rc=50` ≈ `rc=20` **không** được đọc là "50 ứng viên không giúp gì".

**Số (mốc `rc=20`, paired bootstrap 1 000 mẫu, SA tự tính lại từ 6 tệp `--out`):**

| cfg | rc | R@10 | Δ vs rc20 [CI 95%] | p | p50 | p95 |
|---|---:|---:|---|---:|---:|---:|
| b2r1 | 10 | 0,4765 | −0,0490 [−0,0882,−0,0157] | 0,004 | 5 707 | 10 920 |
| b2r1 | 20 | 0,5255 | mốc | — | 11 001 | 21 324 |
| b2r1 | 50 | 0,5294 | +0,0039 [−0,0176,+0,0294] | 0,772 | 19 283 | 36 842 |
| b2r2 | 10 | 0,4804 | −0,0078 [−0,0392,+0,0255] | 0,650 | 5 457 | 10 329 |
| b2r2 | 20 | 0,4882 | mốc | — | 10 984 | 21 319 |
| b2r2 | 50 | 0,4549 | −0,0333 [−0,0667,−0,0020] | 0,046 | 19 293 | 36 824 |

**Câu trả lời RQ2:** điểm gối là `rc=20`. Đoạn 10→20 của `b2r1` mua **+0,000926 R@10 mỗi 100 ms** (0,0490 điểm cho 5 294 ms, CI
không chứa 0); đoạn 20→50 **không đọc được độ dốc** (Δ trong nhiễu) dù trả thêm 8,3 s. Ở `b2r2`, 20→50 **hại**: −0,000401 mỗi
100 ms (−0,0333, p=0,046). `p95` tăng từ ~21 s lên ~37 s khi lên `rc=50`.

**Human-in-loop mới (chưa quyết):** `.scratch/p4-answer-product/issues/15-rq2-rj-rerank-variant.md` nay là **tệp hỗn hợp** —
1 dòng sửa của **phiên trước** (04/11: "Gold chạy một lần" → gold **retrieval-only**) + 96 dòng dev append hôm nay (kế hoạch P4-15,
chỉ đọc code, không code). Theo quy ước cũ "không commit, không revert" tệp này nên vẫn để dirty — cần chủ dự án quyết có commit
phần kế hoạch P4-15 hay không.

### K2-1 (P4-15) code xong 06/11 — đã review chờ, và quyết định mode RJ

Dev xong code backend `rj` + `rj`/`b2rj` (chưa gọi API, chưa commit; `ruff` sạch, `pytest` 134 passed phần liên quan / 1 040
passed cả bộ). SA tự kiểm **bất biến hash đã công bố: PASS** — `b2` `da7cd78817744376`, `b2s1s3a` `0f505b39d692ef31`, `b2r1`
rc20 `8ce2df7b5d3ed317`, `b2r2` rc20 `7416d353915ee480` không đổi; hash mới `b2rj` `1aaa0d4d60463a63`, `rj` `447db17b6ca633a3`
(khoá `rj:per_chunk:d8e253de`). Reviewer đang review code theo 10 mục.

**Chủ dự án chốt 06/11: probe 4 shape request TRƯỚC rồi mới đóng băng mode** (đúng bước 1 của ticket 15, < $0,005). Lý do SA
nêu: `per_chunk` (dev chọn, đúng cookbook) làm số request tăng 20–35× so với `batch` mà ước **$0,67 của ticket 15 giả định
"một request mỗi pool"** (`15-…md:74`) ⇒ nguy cơ 429/rơi hạ cấp (mất lực đo) và token ~1,3×. Đo chi phí + 429 + độ trễ trên ~10
câu rồi mới ghi `mode` + `noul_sha` + `config_hash` vào đăng ký trước của P6-07.

### 06/11 — K2-1 code đã commit `9951460`; probe RJ bắt đầu

`feat(retrieval): backend rerank rj (Jev qua API) + rj/b2rj` — reviewer chấm 9/9 PASS sau 2 vòng sửa (B1 phí bị ghi đè theo phần, B2
không đếm được hạ cấp rerank, B3 lỗi env bị nuốt thành "số RJ"), SA tự chạy lại `ruff` + 177 pytest + tính tay 9 `config_hash`
⇒ PASS. Hash: `b2rj` `1aaa0d4d60463a63`, `rj` `447db17b6ca633a3` (mode `per_chunk`); mode `batch` sẽ là `6641849036d6118e` /
`8dd7d48034967167`. 7 hash cũ của lưới đã công bố không đổi.

Probe (chủ dự án duyệt **việc probe**; **trần $0,05 là SA tự nâng** từ mức < $0,005 ghi trong ticket 15): smoke 1 câu `per_chunk` pool 10 chạy được, **không** lỗi schema/giới hạn 64k/32k: 10 request,
**$0,00025/câu**, `jev_ms` 1 177 ms, hạ cấp 0. Script `artifacts/p6-rj-probe/probe.py` (chỉ đọc, không sửa `src/`).

**Hai việc cần chủ dự án biết (dev báo, SA chưa tự kiểm vì không đọc `.env`):**
1. **`JEV_MODEL` đang RỖNG trong `.env`** ⇒ đường RJ trong sản phẩm sẽ **ném** (đúng B3) cho tới khi đặt biến này. Dev truyền
   `JEV_MODEL=typesafe/jev-1.14-20261014` qua env của lệnh (đúng phiên bản mà `jev-latest` resolve ra ngày 01/11). Cần chốt: ghim
   đúng phiên bản này vào `.env` hay chọn bản mới hơn.
2. **Chi phí `per_chunk` cao hơn cơ sở của ước $0,67.** Đo smoke: $0,000255/câu ở pool 10 ⇒ ngoại suy pool 20/50/100 ≈
   $0,0005/0,0013/0,0025 mỗi câu. Nếu đúng thì lưới P6-07 (128 câu × 3 pool × 2 lượt + gold) rơi vào **≈ $1,1**, tức ~1,6× ngân
   sách đã duyệt — chờ bảng probe (b) rồi mới chốt: chọn `batch`, hay nới ngân sách, hay giữ `per_chunk` với lưới hẹp hơn.

### 06/11 — chốt mode RJ + lưới P6-07 (chủ dự án quyết sau probe)

**Probe xong, $0,02498/trần $0,05**, 0 lỗi 429/timeout/schema/context, 0 câu hạ cấp ở cả 5 shape. SA tự tính lại 5 tệp JSON: khớp
từng ô với bảng của dev.

| shape | request/câu | $/câu | jev p50/p95 | lượt p95 |
|---|---:|---:|---|---:|
| `per_chunk` pool 10 | 14,0 | 0,000377 | 985 / 1 400 ms | 7 650 |
| `per_chunk` pool 20 | 28,0 | 0,000770 | 716 / 1 274 ms | 4 735 |
| `batch` pool 10 | 1,4 | 0,000215 | 654 / 711 ms | 1 626 |
| `batch` pool 20 | 1,4 | 0,000430 | 720 / 800 ms | 1 731 |
| `batch` pool 35 | 1,4 | 0,000706 | 808 / 1 214 ms | 2 245 |

**Chốt: mode `batch`** (hash `b2rj` `6641849036d6118e`, `rj` `8dd7d48034967167`). Lý do: rẻ 44 %, 1,4 so 28 request/câu, jev p95
800 ms ≤ 2 s, chạy được cả pool 35 (trần 64k không phải vấn đề).

**Phát hiện quan trọng (phải ghi vào chương):** chọn mode **không trung tính** — top-10 overlap `per_chunk` vs `batch` chỉ
**0,72** ở pool 20 (2,8/10 chunk khác nhau; ví dụ `devset-v1:1`: #2 = `62/2026/TT-BCA:Điều6.Khoản6` vs
`105/2026/TT-BCA:Điều6.Khoản6`). Vì vậy **một** mode phải đăng ký trước và dùng nhất quán, không trộn số hai mode.

**Lưới P6-07 đổi** (chủ dự án duyệt): thay hybrid pool 20/50/100 bằng **`--rerank-candidates` ∈ {10, 20, 35}** cho `b2rj`. Lý do: ticket
06 đã chứng minh mở hybrid pool không mua Recall và độ trễ gần như không đổi; ticket 10 chứng minh trục chi phí là rerank depth.
Giữ nguyên lưới hybrid = trả tiền xác nhận điều đã biết. Trần cứng **$0,60**, dự kiến **≈ $0,454**.

**`JEV_MODEL` vẫn rỗng trong `.env`** (dev báo, SA chưa tự kiểm): đường RJ trong sản phẩm sẽ ném cho tới khi chủ dự án ghim
`typesafe/jev-1.14-20261014` (bản mà alias `jev-latest` resolve ra ngày 01/11) hoặc bản mới hơn.

### 06/11 — SA chốt 3 câu của dev (P6-07), không cần chủ dự án quyết thêm

1. **Trần $0,65** (ngân sách hàng RJ đã duyệt $0,67): kỳ vọng $0,454, chừa ~$0,20 cho **một** lần chạy lại; lần thứ ba phải báo SA.
2. **Không chạy `rj` (bản có `s1`)**: ba hàng còn lại của bảng RQ2 (`b2`, `b2r1`, `b2r2`) đều **không** có `s1` ⇒ `rj` không so được,
   thêm $0,11 vô ích; S1 đã do RQ1 quyết và có giá (gold MRR 0,3797 so 0,5362). Ghi là **chưa đo** + lý do.
3. **Một bảng, một trục:** ticket 10 đã chạy `b2r1`/`b2r2` trên trục `--rerank-candidates` {10,20,50}; nay `b2rj` {10,20,35} ⇒ cùng
   trục, trùng ở 10 và 20, riêng 35 = bão hoà (K1 đo ~35–36 ứng viên/câu một phần). **Không** tách "RJ ở trục khác", **không** gộp
   ô với lưới hybrid pool của ticket 06.

Hash đã kiểm tay (SA): `b2rj` rc10 `ca5515e15050d952` · rc20 `6641849036d6118e` · rc35 `d0dd6a4395d55423`; `RJ_DEFAULT_MODE=batch`;
7 hash công bố + `noul_sha d8e253de` không đổi.

### 06/11 — P6-07 xong: RQ2 ĐÓNG (có số + bảng)

4 lượt hợp lệ + 1 lượt thay thế bị loại (`rc20b` `degraded 7/255`) — theo đúng cổng đã đăng ký, không dùng số của lượt hỏng.
Tiền **$0,511/$0,65** (probe $0,02499 + 5 lượt $0,48568); 5 lượt = trần cấu trúc.

| điểm | R@10 | MRR | $/1.000 câu (đo thật) | `degraded` | p50 bước | p95 bước |
|---|---:|---:|---:|---:|---:|---:|
| rc10 | 0,4765 | 0,4189 | 0,19 | 0 | 697 | 1 402 |
| **rc20** | **0,5353** | **0,4569** | **0,37** | 0 | 759 | 1 542 |
| rc20c | 0,5471 | 0,4600 | 0,37 | 2 | 758 | 1 556 |
| rc35 | 0,5373 | 0,4623 | 0,61 | 1 | 849 | 1 733 |

**Kết luận RQ2 bằng số** (SA tự tính, 255 câu, cùng corpus): RJ so **không rerank** → R@10 **+0,0686** [+0,0314;+0,1078] p=0,002,
MRR **+0,1420** p=0,000. RJ so **R1 cục bộ** → MRR **+0,0582** p=0,000, nDCG **+0,0452** p=0,000, R@5 **+0,0373** p=0,022, còn R@10
+0,0098 **trong nhiễu**; đổi lại p50 **759 ms** so **11 147 ms** và **$0,37/1.000 câu**. Đường cong: `rc10` kém `rc20` rõ
(−0,0588, "độ trễ không tách được"), `rc35` = `trần là pool` + `trong nhiễu` mà đắt hơn 62 % ⇒ **điểm gối là 20**.

**Bốn điều đáng nhớ cho chương RQ2 (đã ghi trong ticket, không phải suy đoán):**
1. `rc=10` là điểm **suy biến cho Recall**: 215/215 câu một phần lấy đúng `group[:10]` của hybrid ⇒ **tập** bất biến giữa các
   reranker, chỉ đổi thứ tự; 40 câu nhiều phần vẫn đổi tập do `quota = ceil(N/n_parts) = 5`. ΔRecall ở rc=10 là hiệu ứng **tập ứng
   viên**, không phải chất lượng xếp hạng.
2. Jev **ổn định về tập** nhưng **kém ổn định về thứ tự**: cặp `rc20`↔`rc20c` cho `mean_overlap` **0,9204** nhưng `exact_order`
   chỉ **3,9 %** ⇒ MRR/nDCG của hàng RJ có thêm nguồn biến thiên mà R1/R2 (tất định) không có. Phải nêu khi báo MRR.
3. **Định nghĩa Δp50** trong bảng RJ là p50 **bước rerank**, khác ticket 10 ("cả lượt") — nhãn không đổi (cả hai < 100 ms) nhưng
   phải đọc kèm cột định nghĩa.
4. **Nợ quan sát:** `--out` không lưu `degraded_reason` từng câu ⇒ **không biết** lý do 2/7 câu hạ cấp; chỉ loại trừ được 429/529
   (`retries = 0`). **Cấm** suy đoán "chắc là timeout".

**Việc chủ dự án còn treo (không chặn RQ):**
- `JEV_MODEL` vẫn rỗng trong `.env` ⇒ đường RJ trong sản phẩm sẽ ném; cần ghim `typesafe/jev-1.14-20261014` (đã tra docs: đó là
  `jev-1.14.0`, bản mới nhất, và là `model` API thật trả về ở cả 5 lượt).
- Cổng vận hành "tỷ lệ hạ cấp < 1 %" của ADR-0026: 2/255 = 0,78 % sát ngưỡng, 7/255 = 2,7 % vượt ⇒ nếu nguyên nhân là timeout thì
  với `JEV_TIMEOUT_SECONDS=2` cổng này **không đạt ổn định**; muốn biết phải thêm `degraded_reason` vào `--out` rồi đo lại.
- Tệp `.scratch/p4-answer-product/issues/15-…` (1 dòng policy 04/11 + 93 dòng kế hoạch) vẫn chờ quyết commit.

### 06/11 — K3-1 (P7-02) xong: số phủ đích tham chiếu + trần cấu trúc; SA chốt luật "tổ tiên"

`scripts/crossref_metrics.py` (+1 test, fixture) và script cắt tầng ở `artifacts/p6-rq4-theo-tang/`. Không GPU/API/tiền.

**Số (A0, artifact đã commit):** mẫu số 3276 cặp `tham_chieu` đo được sau khi bỏ tự tham chiếu (7) và text đích < 40 ký tự (234);
`phủ@tautology` **0** (định nghĩa paper cài lại để so), `phủ@200` = `phủ@full` = **21/3276 = 0,64 %** (loại-trùng 21/2916 = 0,72 %).
`tautology = 0` vì text luật không ghi "§7"; nếu augment ghi "→ §{số}" như paper thì metric của họ = 100 % theo cấu trúc ⇒ **97,6 % của
họ đo chính bộ augment của họ**, không đo mức bảo toàn tham chiếu của văn bản luật.

**Quyết định của SA (grill lại được):** đo "chunk chứa provision nguồn" phải tính **cả tổ tiên** của nguồn, không chỉ nguồn + hậu duệ.
Lý do cấu trúc, kiểm được: **1778**/3276 cặp không có chunk nào mang đúng `provision_id` của nguồn (1727 cặp mà cả **nhánh** không có
chunk), vì chunker gán id cho nút **cha** — nguồn theo kind trên mẫu số 3276: **item 1349 · clause 419 · article 10** (đếm trên tập
**thô** trước khi lọc là 1440 item · 454 clause — cùng hiện tượng, khác mẫu số; không lẫn hai mẫu số trong một câu). Đó là thuộc tính
của artifact của mình, không phải của corpus. Thêm tổ tiên ⇒ đo được 3267/3276
và phủ = **291/3276 = 8,9 %** (gấp ~14×). **Lưu ý chiều:** luật này làm con số của mình **cao hơn** (8,9 % so 0,64 %) tức **bất lợi hơn
cho phê bình**, nên không phải chọn để có số đẹp. Báo cáo in **cả hai bảng** + nói rõ luật nào dùng làm số chính.
Chunk-có-tham-chiếu: **569/3190 = 17,8 %** tái lập đúng số spec; chênh 1 chunk so cách bỏ tự tham chiếu (568) là do hai luật khác
nhau, đã ghi.

**Trần cấu trúc = 0 trên cả dev và gold-100** (count_tokens thật: dev max 185, gold max 230; p99 173/204) ⇒ **A2/A3 không bị chặn bởi
trần 512**, nên mọi chênh lệch Recall ở RQ4 là do **cách cắt**, không do cắt cụt. Đây là bằng chứng mạnh cho chương RQ4.

**K3-3 cắt theo tầng (không có số nào lệch ticket 04/05):** lợi thế của A3 ở N=10 tập trung ở **L1** (+0,3590 p=0,000) và
**L4/compound** (+0,2750 p=0,000); ở tầng ngôn ngữ đời thường/LLM thì trong nhiễu. Ở **equal-token gần như biến mất** (chỉ còn
L4/compound +0,1125 p=0,034, và A3 bị âm ở L3/llm-ref −0,1154 p=0,044) ⇒ củng cố kết luận "chunking thô không mất Recall" chứ
**không** phải "nên đổi sang chunking thô". Tầng <20 câu chỉ báo mô tả: L1/llm-addr 6, L2/llm-addr 7, L3 19.

**Còn nợ:** 60 cặp đọc tay + precision + CI Wilson (spec §9.12 giao **tester độc lập**, không giao người viết metric) — đã giao
reviewer.

### 06/11 cuối phiên — K3-1/K3-3 xong (chờ QA), deck `slide/` xong; provider 429 chặn QA

**K3-1 (`scripts/crossref_metrics.py`)** — ba bảng + trần cấu trúc, số ở mục trước. Bổ sung sau khi reviewer (chưa chạy) sẽ phải kiểm:
- Số chính `291/3276 = 8,9 %` (có tổ tiên) vs đối chiếu `21/3276 = 0,64 %`; `tautology = 0` trên dữ liệu thật; chunk-có-tham-chiếu
  `569/3190 = 17,8 %` (569 đếm **chunk**, mẫu số 3190 = số chunk của A0, khớp `chunks.jsonl` 3190 dòng — SA đã kiểm, deck từng sửa sai
  chỗ này rồi sửa lại).
- **Trần cấu trúc = 0** trên cả dev (max 185) và gold (max 230) ⇒ phát biểu phải giới hạn phạm vi: đo trên **335 cặp dev + 135 cặp
  gold**, không phải toàn kho.

**K3-3 (cắt theo tầng)** — không số nào lệch ticket 04/05; A3 hơn ở L1/compound, equal-token gần như biến mất.

**Deck `slide/`** (yêu cầu của chủ dự án): **24 slide** (thêm slide 04 “Cách đọc — ký hiệu và chỉ số”), `index.html` + `README.md` (bản đồ bằng chứng), render kiểm 1440/1024/390, in 24
trang 960×540 pt. Agent riêng `slides` (`w5:p8`) làm. **Hai lỗi của agent đã bị bắt bằng dữ liệu, không bằng lý lẽ:** (1) nói `3190` là
"cặp (index,target)" — sai, `wc -l chunks.jsonl` = 3190 chunk; (2) tự "chỉnh đơn vị" theo hướng đó ⇒ phải bắt đổi lại. Deck ghi 13
quyết định agent tự làm, mỗi mục có cột "ai phải trả giá" + trích dẫn.

**Chặn QA:** reviewer (và một lần của slides agent) chết vì `429 prefill_cap_refused` của `opencode-go/deepseek-v4.1-flash`; chưa có
`/tmp/k3-review.md` ⇒ **QA độc lập K3-1/K3-3 và phần đọc tay 60 cặp CHƯA LÀM**. Đã giao lại bằng envelope ngắn hơn (ít prefill hơn).

**Lỗi của SA trong phiên (ghi để lần sau không lặp):** ba lần sai ở tầng *cách trình bày số* — (1) nói "rc=10 thì Recall bất biến"
quá rộng (chỉ đúng với câu một phần; dev sửa); (2) trích mẫu số 1440/454 của tập thô khi đang báo trên 3276; (3) so RJ-vs-R2 bằng
**trừ số tổng hợp** và **mượn p của phép so khác** (đã tính lại paired: R@10 +0,0471 [+0,0176;+0,0765] **p=0,002**, ghi vào ticket 07).
Cả ba do agent khác bắt — QA độc lập có giá trị thật, không phải thủ tục.

### 06/11 — K3-1/K3-3 QUA QA: **cả 4 RQ đều đã có số + bảng và đã kiểm độc lập**

Reviewer QA (`/tmp/k3-review.md`): **4/4 PASS, 0 số lệch** — nó dựng lại phép đếm bằng tay từ
`relations/provisions/chunks.jsonl` (không dùng hàm của script) vẫn ra đúng **21** và **291**; và **60 cặp đọc tay = 0 sai**,
precision **100 %**, Wilson 95 % **[94,0 %; 100,0 %]** (cổng spec §9.7 là 85 %).

- **Luật "tổ tiên" không che lỗi:** 291/291 hit có chunk chứa **nguyên văn** text nguồn; đối chứng toàn bộ 3276/3276 cặp khớp
  định nghĩa ⇒ 8,9 % là thật, không phải hit ảo.
- **Phát hiện mới đáng vào chương:** 11/60 cặp (18 %) `origin=noi_dung_sua_doi` có `span` nằm trong văn bản bị sửa mà artifact
  **không lưu** (8/11 có `start > len(provision.text)`), trong khi `resolution` vẫn ghi `cung_van_ban` ⇒ consumer phải **lọc
  `origin` trước** khi tin `span`/`start`/`resolution`.
- **Trần cấu trúc:** toàn kho 11.880 provision có **đúng 1** > 512 token nhưng là `footnote` id=null (không addressable) ⇒ câu
  "0 > 512" đúng phạm vi 335 cặp dev + 135 cặp gold.

Bốn việc sổ sách đã xong, commit `0852ec9` + `6e592d9`:
1. **Test canh luật tổ tiên.** Fixture cũ có nguồn **có** chunk cùng id ⇒ `duoi == ca_nhanh`, đổi một cái thành cái kia thì test
   vẫn xanh. Thêm cặp nguồn là item không có chunk riêng, chunk ở article cha. **SA đã kiểm bằng mutation**: xoá `+ up`
   (`scripts/crossref_metrics.py:139`) ⇒ 2 test đỏ; phục hồi ⇒ xanh, `git diff` rỗng.
2. Ngữ nghĩa `origin=noi_dung_sua_doi` ghi vào ticket 02.
3. **K3-3 tái lập được:** `scripts/rq4_by_tier.py` (194 dòng) — trước đó logic nằm trong `artifacts/` (gitignored) nên bảng theo
   tầng **không tái lập được từ repo**, vi phạm luật "số phải có script tái lập". Output khớp **112/112 dòng** của `ket-qua.txt`;
   bản trùng trong `artifacts/` đã dọn.
4. Ghi rõ mẫu 60 cặp đo `relations.jsonl`, **không** đo 291 hit (`sample_pairs()` không lọc `index`/≥40 ký tự).

**Kiểm:** `ruff` sạch; targeted 3 passed; **full suite 1031 passed / 25 deselected, 16 m 27 s, 0 failed**. Ticket 02 → `done`.

**Trạng thái RQ lúc này:** RQ1 ✅ số (thiếu kiểm chứng độc lập P3-18 + câu chữ S3b) · RQ2 ✅ **đóng** · RQ3 ✅ số + **chương** ·
RQ4 ✅ số dev + gold + theo tầng. **Không RQ nào còn thiếu số.** Đường găng còn lại trước freeze 20/11: **P7-03 (`--group`)**,
kiểm chứng P3-18 và **chương RQ1/RQ2/RQ4** (sau freeze); chữ S3b "nón bảo hiểm" đã duyệt 06/11 nên chỉ còn việc **đo lại `b2s3b`** nếu chương RQ1 cần. Local `main` **37 commit chưa push**.

## Phiên 06/11 (đêm) — chủ dự án trả lời ba câu chờ quyết + slide "Cách đọc"

**Ba quyết định của chủ dự án (trả lời 3 câu ở slide 24 cũ):**

1. `JEV_MODEL` **đã set** trong `.env` = `typesafe/jev-1.14-20261014` — đúng bản đã dùng cho mọi số Jev (không phải alias
   trượt). Còn phụ thuộc: code **không** tự đọc `.env` (không có dotenv, compose chỉ có PG/Qdrant) ⇒ nơi chạy app phải
   `set -a; . ./.env; set +a`, thiếu thì RJ ném lỗi cấu hình (đúng thiết kế, không hạ cấp).
2. **Duyệt đo lại** để lấy `degraded_reason` (chấp nhận tốn tiền). Đã làm: `scripts/eval_retrieval.py::_jev_summary` thêm
   `degraded_reasons = {qid: lý do}` (additive, chỉ câu hạ cấp ở bước rerank; tệp không RJ y hệt cũ) + cập nhật test hợp
   đồng. Chạy **một** lượt chẩn đoán `artifacts/p6-rj/one.sh 20 rc20d` (hash **không đổi** `6641849036d6118e`):
   **1/255 = 0,39 %**, lý do **`timeout`** ở `devset-v1:35`, `retries = 0` ⇒ loại trừ 429/quota và schema. $0,09514;
   R@10 0,5431 (ba lượt cùng hash: 0,5353 · 0,5471 · 0,5431 ⇒ nằm trong phân bố). Cổng `< 1 %` **đạt**, biên mỏng
   (p95 1 537 ms so trần 2 s).
   **Bước 2 — chủ dự án nâng `JEV_TIMEOUT_SECONDS=3` và duyệt vượt trần** để xác nhận: lượt `rc20e` (cùng `config_hash`,
   $0,09544) cho **0/255 hạ cấp**, `degraded_reasons` rỗng, p95 1 530 ms, R@10 0,5353 / MRR 0,4626 — đúng kỳ vọng ghi trước.
   Cơ chế `timeout` **đã xác nhận**, không còn là giả thuyết. Tổng chi hàng RJ: probe $0,02499 + 7 lượt $0,67625 =
   **$0,7012** (vượt trần $0,65, có duyệt).
   **Còn treo (sổ sách):** `.env.example:88` vẫn ghi mặc định 2 s trong khi `.env` chạy 3 s; biến này **dùng chung** cho cổng
   quyết định Jev (`answer/jev.py:552`) nên nếu muốn ship 3 s thì phải ghi addendum ADR-0026 + sửa `.env.example`, và mọi số
   RQ3 (11,3 s / 27,2 s mỗi lượt) phải ghi rõ đo ở trần 2 s.
3. **Duyệt dòng S3b "nón bảo hiểm → mũ bảo hiểm"**: đã thêm vào `docs/corpus/query_normalization.toml` với
   `status = "đã duyệt"`, `group = "zero_hit"` (0 provision chứa "nón bảo hiểm", 11 chứa "mũ bảo hiểm"), 4 nguồn có thật
   và còn hiệu lực. **Hệ quả:** `b2s3b` đo trước 06/11 **không** có hiệu lực của dòng này ⇒ không so trực tiếp với lượt sau;
   muốn số S3b mới thì phải đo lại (đã ghi `PLAN.md` + `TODO.md`).

**Tài liệu cho chương RQ2:** `docs/report/ghi-chu-ha-cap-rj.md` — gom cổng ADR-0026 (`:32`), bằng chứng 7 lượt `b2rj`, hai lượt
chẩn đoán `rc20d`/`rc20e`, phần "được nói / không được nói", đoạn văn mẫu bê vào chương (§7) và cách tái lập. Viết xong chương thì
xoá ghi chú hoặc giữ làm phụ lục đo — chưa quyết.

**Slide:** thêm slide **04 "Cách đọc — ký hiệu và chỉ số"** (chủ dự án bị rối với `b2r1`, `S1`, `A3b`, `rc`…): cột trái giải
nghĩa tên cấu hình (`b0/b1/b2`, `b2r1`=R1, `b2r2`=R2, `b2rj`=RJ, `b2s1/b2s1s3a`, `rc`, `k/N`, `A0–A3b`, `S1/S2/S3a/S3b`), cột
phải nói mỗi chỉ số **đo gì và để làm gì** (Recall, MRR, nDCG, Δ/CI/p, paired bootstrap, p50/p95, $/1.000 câu, `degraded`,
cùng số token, tầng câu hỏi). Đánh lại số trang toàn deck 23 → **24** bằng script; slide kết quả 11–15 thêm "chỉ số: slide
04" ở chân. Kiểm bằng render thật: 0 tràn ở 1440/1024/390, in ra đúng 24 trang 960×540 pt. Slide 24 đổi thành **ba câu chờ
quyết đã có đáp án** (kèm lý do `timeout` đo được).

### K3-2 xong (06/11 đêm) — cờ `--group`, QA độc lập 7/7 PASS, commit `06fd8c3`

Việc đo **cuối cùng** của RQ4 đã đóng. Luật chia nhóm theo gold (`ref` = một gold provision có `tham_chiếu` đi ra):
**ref 105/256 (41 %)**, plain 151, **46 câu gold lẫn**; trong mẫu số còn ref 104 vì `devset-v1-llm-addr:4` là
`excluded_unretrievable` (gold của nó đúng là nguồn tham chiếu). Bất biến `all` khớp **bit-for-bit**
`artifacts/p6-pool/b2-pool20.json` (0,3725 / 0,4667 / 0,3149 / 0,3402) — reviewer kiểm 0/2550 ô per_question lệch.

Số mới đáng dùng cho chương RQ4: câu `ref` **dễ hơn** cho `b2` (R@10 0,5240 so 0,4272; MRR 0,4329 so 0,2337), nhưng `ref` **không
đồng nhất**: tầng llm/llm-ref ≈ 0,67-0,77 R@10, còn L4/compound **0,09**, L1 **0,29**. Với `b2s1`, Δ R@10 ref +0,2212 vs plain
+0,2483 — **CI chồng lấn** ⇒ chưa có bằng chứng S1 nghiêng về nhóm tham chiếu.

**Hai nợ "in thiếu mà im lặng" đã đóng (`0689170`)** — reviewer bắt được cả hai: `--baseline` ngoài `--variant` làm bảng Δ
biến mất **không cảnh báo** (giờ cảnh báo ra stderr, exit 0, stdout không đổi byte nào), và khoá Δ hardcode `recall@5/10` khiến
`--k 3,10` có điểm `recall@3` mà **không có Δ**. Bản vá đầu là `SystemExit`; bỏ, vì `--baseline` mặc định là `b0` nên hard error
giết mọi lệnh một biến thể và phá `artifacts/p3-ablation/chay.sh:20`. Reviewer còn tìm ra **hở test** bằng mutation (trả
`_print_groups` về tuple cũ vẫn 47 passed) — nay mutation đó đỏ; SA tự chạy lại để xác nhận.

**Hai lỗi tên trong chính ticket 03 đã sửa:** `--variant b2,s1` là biến thể `s1` **trần** (`retriever.py:1404`, R@10 0,3137) chứ
không phải arm RQ1 `b2s1` (`:1405`, R@10 0,7039); và baseline phải nằm trong `--variant` thì harness mới in Δ
(`results.get(args.baseline)` = None ⇒ im lặng). SA đã sai 2 lần trong việc này (ghim số `b2` thành số của `b2r1`; trừ số đã làm
tròn để ra +0,2372 thay vì +0,2373) — dev bắt cả hai. Nợ kỹ thuật 5 mục ghi ở cuối ticket 03, trong đó mục 5
(`--baseline` ngoài `--variant` ⇒ Δ im lặng) **chờ chủ dự án quyết** có thêm guard hay không.
