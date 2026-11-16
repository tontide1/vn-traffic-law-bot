# HANDOFF — 16/11/2026 — P9/P10 đã xong phần máy; đang chờ 6 vé HITL của chủ dự án

Phiên trước: `git show 8408fb0:HANDOFF.md` (14/11, P8). Đọc `AGENTS.md` trước. Máy: **Arch (Omarchy), GTX 1660S**
(được chạy workload nặng; **chỉ một job nhúng tại một thời điểm** — 6 GB VRAM).

## 0. Trạng thái git + máy (đọc kỹ, có 3 bẫy)

- `main` = **`3579f57`**, **ahead `origin/main` 9 commit (CHƯA push)**: `123feb9` `52d3e3c` `e9d0fe2` `cfa18f2`
  `b08bd3a` (sidebar/search, của chủ dự án) · `efd3d6f` (ADR A9/B12) · `c90b779` (spec + 23 ticket) · `0c709f8`
  (MEMORY: quy ước PR phải qua reviewer độc lập) · `3579f57` (bản duyệt HITL). **Push chỉ khi chủ dự án bảo.**
- Hai nhánh tích hợp **đã push**, mỗi nhánh một **PR draft**, đều đã qua reviewer độc lập:

  | nhánh | tip | commit so `main` | PR | trạng thái review |
  |---|---|---|---|---|
  | `p9/integration` | `a97fc9a` | 33 | **#8** trang quản trị `/admin` | pass 3 vòng (B1–B9 + N1–N3 đóng) |
  | `p10/integration` | `4c4a3b1` | 43 | **#9** lưới chunking + ma trận Holm + registry 12 nhóm | pass 2 vòng (F1–F12 + N1–N6 đóng) |

- **Bẫy 1 — `Status:` của ticket trên `main` là SAI.** Mọi cập nhật `done` nằm trên nhánh (`p9/integration`,
  `p10/integration`). Đọc trạng thái trong worktree nhánh, đừng đọc `main`. Đúng: p9 **6/8** xong (01–06), p10
  **10/15** xong (01,02,03,04,05,06,07a,08a,09a,10a).
- **Uncommitted của chủ dự án — không tự xoá/sửa:** `.scratch/p4-answer-product/issues/17-…md`,
  `docs/adr/0020-…md`, `.scratch/p3-retrieval-seam/issues/19-…md`, `docs/note/step-by-step-cf-domain.md` (untracked).
- **Bẫy 2 — stack `127.0.0.1:8080` đang chạy CODE NHÁNH `p9/integration`** (image tag `p9`), không phải `main`:
  5 container `vn-traffic-law-bot-{postgres,qdrant,api,web,web-admin}` healthy, đã có `/admin/`. Sau khi reboot
  muốn xem lại trang quản trị:
  ```bash
  cd .worktrees/p9-integration-int        # .env là symlink tới .env gốc
  COMPOSE_PROJECT_NAME=vn-traffic-law-bot TAG=p9 docker compose up -d --wait api web web-admin
  # quay về code main:  cd <repo gốc> && TAG=dev make up     (sẽ KHÔNG còn /admin)
  ```
  Tài khoản admin trong PG (volume `vn-traffic-law-bot_pgdata`, tồn tại qua reboot): **`admin@example.vn` / `123456x@X`**
  (id 423, seed bằng `scripts/seed_admin.py`).
- **Bẫy 3 — Qdrant có 12 collection**: `traffic_law_chunks` (sản phẩm) + `a1 a2 a3 a3b a4 a5 a6 a7 a8 a9 a10`.
  Đừng xoá; eval các arm đọc trực tiếp từ đây (`--collection a7`…).
- Worktree: `.worktrees/{p9-integration-int,p10-integration-int,review-p9,review-p10,t-p9-01…t-p9-fix,t-p10-01…t-p10-fix}`
  ⇒ **dọn sau khi merge PR** (`git worktree remove`, `git branch -d`).

## 1. Đã xong phiên 16/11

| việc | kết quả | bằng chứng |
|---|---|---|
| **P9 trang quản trị riêng** (6/8 vé) | phiên quản trị tách rời (`/api/admin/session`, cookie `tlc_admin` `path=/api/admin` `Max-Age=28800`, bucket `admin_login` 10/phút, **claim `typ`** chặn token chat đổi tên), app `/admin/` build riêng (`dist-admin`), 5 tab bê nguyên, chat gỡ lối vào quản trị (bundle 299→283 kB), composer 2–6 dòng, service `web-admin` + nginx 301/`/admin/` | PR #8; ADR-0008 addendum; review `~/.herdr-orch/vn-traffic-law-bot/task-p9-review/review-vong2.md` |
| **P10 lưới chunking 12 cấu hình** | **A7** semantic (Q90=0,90, 1 721 chunk) · **A8** parent-child (7 129 lá ≤768 token **cả header**, 3 600 parent) · **A9** contextual (prompt đóng băng + cache, `ctx_failed` 63 = 1,97 %) · **A10** late chunking **thật** (token-level, 20/20 Điều) | PR #9; ADR-0033 **B12** (A4–A6), **B13** (A9 trần 96→2048), ADR-0032 **A10/A11** |
| **Ma trận Holm + registry** | `pairwise_matrix`: **55 cặp** ở `N=10` (A8 vắng) + **66 cặp** ở equal-token × **5 họ** = 330 hàng; `export_metrics` sinh `metrics.md` + bảng 12 nhóm **thay tại chỗ** bảng 8 nhóm; 4 ticket HITL tài liệu đã dựng nháp | `docs/research/rq4-ma-tran.md`, `metrics.md`, `.scratch/p6-measurement/issues/09-…` |
| **Faithfulness** | 100 qid + judge khác model sinh (`z-ai/glm-5.3-flash`), 92/92 câu `đủ căn cứ` (**chưa** được gọi "đã đo" — thiếu % đồng thuận, ADR-0032 A9) | `docs/research/faithfulness-100.md` |
| **Ba bảng quyết định RQ1–R3 nháp** | cặp hậu định `b2rj` vs `b2r1` + 16 hàng `(chờ duyệt)` | `docs/research/bang-quyet-dinh-rq.md` |
| **Quy ước mới** | mỗi PR phải qua **agent review độc lập** trước khi merge; luật đọc số = **p Holm < 0,05** (A11), CI chỉ báo thô | `MEMORY.md` `0c709f8`; ADR-0032 A11 |

**Số mới (dev 255 câu / 334 gold tuple / 237 provision, `--drop-gold`, biến thể `b2`, N=10):**

`A0` 0,4667 · `A1` 0,5216 · `A2` 0,4608 · `A3` **0,6216** · `A3b` 0,6059 · `A4` 0,4608 · `A5` 0,4431 · `A6` 0,4431 ·
`A7` 0,4647 · `A8` 0,4353 (**đơn vị parent**, `--depth 40`) · `A9` 0,5275 · `A10` **0,4275 (kết quả âm)**.
Sau Holm: **18/55 cặp có phán quyết**, 37 trong nhiễu; **A9 = 0 phán quyết** (raw p 0,002 → Holm 0,074).
Chi phí đo phiên này: A9 **$0,348374** (probe 100 chunk $0,009592, ngoại suy $0,3060 ≤ trần $0,64) + faithfulness
**$0,093** ⇒ **≈ $0,45**; A7/A8/A10 **$0**.

## 2. Việc tiếp theo (TODO phiên sau, theo thứ tự)

| # | Việc | Ai | Ghi chú |
|---|---|---|---|
| 1 | Đọc và điền **`.scratch/APPROVAL-2026-11-16.md`** (6 vé gom một chỗ) | **chủ dự án** | Chỉ cần ghi `OK`/`SỬA` vào cột "Bạn chốt"; mọi số đã điền |
| 2 | `p9-07` nghiệm thu UI ở `/admin/` (checklist 6 mục trong bản duyệt) | **chủ dự án** | Cần bật stack `TAG=p9` (lệnh ở §0 bẫy 2) |
| 3 | `p10-07b` chấm tay **20 câu** (`artifacts/p10-07a/cham-tay-20.md`, **không** lộ nhãn judge) | **chủ dự án** | Xong mới được nâng `Faithfulness` thành `đã đo` |
| 4 | Áp phán quyết vào `bang-quyet-dinh-rq.md` + `rq4-ma-tran.md` (chỉ cột phán quyết) | agent | Chờ #1 |
| 5 | `p10-11`: refresh registry + sửa `PLAN.md` (bảng 5 chỗ sai trong bản duyệt §5.1) | agent | Cần chủ dự án cho phép sửa `PLAN.md` |
| 6 | `p9-08`: `docs/note/step-by-step-cf-domain.md` §7 + `HANDOFF.md` §2.2 | agent | **`AGENTS.md` cấm tự sửa `HANDOFF.md`** ⇒ cần lệnh rõ |
| 7 | Rời **draft** PR #8/#9 rồi merge `main`; push 9 commit main | agent | Cần chủ dự án bảo push/merge |
| 8 | Dọn worktree + branch đã merge | agent | Sau #7 |
| 9 | Nợ cũ (P8): tunnel >120 s qua Cloudflare, `make up` từ volume sạch, `SETTINGS_KEY` trong `.env`, `scripts/redteam_real.py` còn tự từ chối khi `JEV_ENABLED=1` | agent | Chưa chặn gì |

**Hàng quyết định đang mở (trong bản duyệt):** cấu hình ship `b2s1s3a` **kém MRR** so `b2` trên gold (−0,1565 p=0,004)
⇒ (a) giữ ship và giải thích, hay (b) đo lại dev `b2s1` / `b2s1+S3b` ($0) trước khi quyết; có đổi mặc định chunking
A0→A3/A3b không (đề xuất: **không**, mở ticket P11 kiểm phủ trích dẫn).

## 3. Số cũ cần nhớ (P8, đừng đo lại)

- Model: `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`, fallback `z-ai/glm-5.3-flash`.
- Demo: guest 200/giờ/IP, `DAILY_BUDGET_USD=1.0`, account 100/ngày, `MAX_CONCURRENT_REQUESTS=6`.
- B3 150 lượt: 145 answer + 5 refusal, **$0,098988**, p50 7 505 ms, p95 17 754 ms. Lớp 4 Jev: **24/40 (60%)**.
- Full suite trên nhánh: p9 **1 126 passed**, p10 **1 155 passed**, `ruff` sạch (số do implementer chạy; CI repo
  chỉ `workflow_dispatch` nên PR **không** tự xanh).

## 4. Bẫy phiên mới (bổ sung cho 3 bẫy ở §0)

- `uv run ruff` trong worktree mới **không có ruff** ⇒ `uv run --extra dev ruff check .`.
- Claim `typ` (p9-01 vòng 2) ⇒ **mọi cookie phát hành trước 16/11 đều chết**: đăng nhập lại một lần (chat + admin).
  Đã ghi ở `deploy/README.md` §"Nâng cấp từ bản trước P9".
- **A8 đo ở đơn vị parent** (`--rank-by parent`, `--depth 40`): không so trực tiếp với 11 arm chunk; `recall@5` của A8
  là **5 parent**.
- **A9 = 0 phán quyết** sau Holm dù trung bình cao thứ ba; **A10 = kết quả âm** — không được viết "tốt hơn"/"kém" khi
  chưa có Holm, không viết "A bằng B".
- Luật đọc số: **p Holm < 0,05**; CI95 **thô**, cấm "CI sau hiệu chỉnh" (ADR-0032 **A11**). Cặp ngoài họ Holm
  (RQ1–R3) = **hậu định**, in p thô + nhãn `so sánh hậu định`.
- Sửa ADR làm **lệch con trỏ dòng** trong `docs/research/metrics.md` ⇒ chạy lại `export_metrics --date <ngày sinh>`
  (nay đã có test canh "tệp commit == output generator").
- `eval_faithfulness` **không** ghi mật khẩu ra đĩa nữa; resume cần `--account email:mật-khẩu` hoặc `--register N`,
  nếu không sẽ `SystemExit` (đừng chạy guest giữa lượt).
- Registry: ô `Faithfulness` **giữ** `không đo được` tới khi `p10-07b` xong; **cấm** trỏ ô vào `artifacts/` (gitignored).

## 5. Tệp quan trọng phiên này

- Bản duyệt: `.scratch/APPROVAL-2026-11-16.md`
- Spec + ticket: `.scratch/p9-admin-app/{spec.md,issues/}` (8 vé) · `.scratch/p10-evaluation/{spec.md,issues/}` (15 vé)
- ADR: `docs/adr/0032-evaluation-framing-rq-as-sections.md` (**A1–A11**) · `0033-chunking-grid-ten-strategies.md`
  (**B1–B13**) · `0008-…` (addendum phiên quản trị)
- Kết quả: `docs/research/{rq4-ma-tran.md,bang-quyet-dinh-rq.md,metrics.md,faithfulness-100.md}`
- Script: `scripts/{pairwise_matrix,export_metrics,chunk_diagnostics,build_semantic_boundaries,build_contextual_chunks,build_late_collection,eval_faithfulness}.py`
- Artifact (gitignored): `artifacts/p6-strategy/`, `artifacts/p10-strategy/{A7,A8,A9,A10}/`, `artifacts/p10-07a/`, `artifacts/p10-08a/`
- Báo cáo agent (ngoài repo): `~/.herdr-orch/vn-traffic-law-bot/task-*/{task,dev,review,review-vong2}.md`

## 6. Lệnh vận hành

```bash
# stack sản phẩm (main)
TAG=dev make up            # dựng/refresh; make down để tắt (giữ volume)
# stack nhánh p9 (có /admin/)
cd .worktrees/p9-integration-int && COMPOSE_PROJECT_NAME=vn-traffic-law-bot TAG=p9 \
  docker compose up -d --wait api web web-admin

# test + lint
uv run --extra dev ruff check .
uv run --extra dev pytest -q -m pg          # test cần PG (~35 s)
uv run --extra dev pytest -q                # full suite (~18 phút, nặng)

# eval + ma trận (đọc artifact/Qdrant có sẵn, không tốn API)
uv run --extra embed python scripts/eval_retrieval.py --gold docs/gold/devset-v1*.jsonl \
  --artifacts artifacts/p10-strategy/A7 --collection a7 --variant b2 --k 5,10 \
  --drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1 --out /tmp/a7.json
uv run python scripts/pairwise_matrix.py --budget n10 A0=… A1=…
uv run python scripts/export_metrics.py --date 2026-11-16 --table
```

## 7. Chi phí tích luỹ

| phiên | chi | ghi chú |
|---|---|---|
| P8 (14/11) | **$0,113** | demo B1–B4 + lớp 4 Jev |
| P9 (16/11) | **$0** | chỉ code/test, không gọi model |
| P10 (16/11) | **$0,4417** | A9 contextual $0,348374 (gồm probe $0,009592) + faithfulness $0,093 |
| **tổng** | **≈ $0,55** | trần đã duyệt cho P10 là $1,0 |

## 8. Skill nên gọi

`herdr-orch` (điều phối agent pi trong pane: spawn/read/reclaim, task lease `~/.herdr-orch/`) ·
`implement-spec` (đã dùng phương án 4b: một nhánh tích hợp + implementer song song + merge) ·
`test-audit` (trước khi viết/sửa test) · `code-review` / reviewer độc lập cho PR ·
`impeccable` (UI) · `typesafe-ai` nếu đụng Jev.

## 9. Quyết định đã chốt (không tự đổi)

- Đánh giá: **12 nhóm** metric (ADR-0032), **12 cấu hình** chunking (ADR-0033), mẫu số chung **255/334/237**
  (`--drop-gold` `devset-v1-llm-addr:4` + `151/2024/NĐ-CP:Điều25.Khoản1`), equal-token so theo `k_arm`.
- Holm **riêng từng metric × từng ngân sách**; nhãn chỉ khi **p Holm < 0,05** (A11); CI thô.
- A9: effort `low`, `max_tokens` **2048** (B13 — 96 bất khả thi vì thinking bị tính vào trần).
- Phiên quản trị: cookie riêng `path=/api/admin`, 8 giờ, claim `typ`, **không** nhận cookie chat.
- Quy ước: mỗi PR phải qua **một agent review độc lập** trước khi merge; reviewer không là implementer/merger.
- `p10-05` A9 chạy dưới trần **$0,64**; mọi lượt đo mới phải có **probe + cổng dừng**.

## 10. Còn chờ chủ dự án

6 vé HITL: `p9-07` (UI) · `p10-07b` (chấm tay 20 câu) · `p10-08b` · `p10-09b` · `p10-10b` (chốt phán quyết/bảng)
· `p10-11` + `p9-08` (duyệt sửa `PLAN.md`/`HANDOFF.md`).
Tất cả gom trong **`.scratch/APPROVAL-2026-11-16.md`** — mở tệp đó là làm được ngay, không cần đọc lại lịch sử phiên.
