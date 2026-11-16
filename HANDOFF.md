# HANDOFF — 16/11/2026 (tối) — PR #8/#9 đã merge; P9 7/8, P10 10/15; p10-07b chấm xong nhưng chưa ghi sổ

Phiên trước: `git show 1f341f5:HANDOFF.md` (16/11, P9/P10 xong phần máy). Đọc `AGENTS.md` trước.
Máy: **Arch (Omarchy), GTX 1660S** — được chạy workload nặng; chỉ một job nhúng tại một thời điểm (6 GB VRAM).

## 0. Trạng thái git + máy (đọc kỹ, có 6 bẫy)

- `main` = **`7babfc6`**, **ngang `origin/main`** (đã push). Hai PR đã merge trên GitHub:
  **#8 `p9/integration` → `7e0ae43`** · **#9 `p10/integration` → `ab87f26`**.
- **Uncommitted của chủ dự án — không tự xoá/sửa** (4 mục, đã giữ nguyên suốt phiên):
  `.scratch/p4-answer-product/issues/17-…md` · `docs/adr/0020-…md` · `.scratch/p3-retrieval-seam/issues/19-…md` (untracked) ·
  `docs/note/step-by-step-cf-domain.md` (untracked).
- **Đã dọn sạch worktree**: 26 → **1** (chỉ repo gốc), xoá 25 worktree (**79 GB**), xoá 24 nhánh đã merge.
  Còn **1 nhánh local chưa merge**: `p8/05-container-deploy` (upstream đã `gone`).
  ⇒ **`frontend/node_modules` không còn ở đâu**: trước khi `vitest`/`build`, chạy `cd frontend && npm ci`.
- Stack `127.0.0.1:8080` chạy image **`TAG=p9`**, build từ `a2a18fe`. Các commit sau đó (`95428c7`, `38afb65`) là
  **test-only**, `4cdbb42`/`7babfc6` là tài liệu ⇒ **app đang chạy khớp `main` về mặt chức năng**.
  (Lúc chốt phiên 5 container đang `health: starting` vì vừa khởi động lại — chờ healthy rồi hãy test tay.)
- Tài khoản admin: `admin@example.vn`, mật khẩu **không ghi trong tài liệu** (đặt qua `ADMIN_PASSWORD` rồi
  `uv run python scripts/seed_admin.py --email admin@example.vn`, hoặc `make seed-admin`).
  **Cần rotate một lần**: chuỗi cũ từng nằm plaintext trong `HANDOFF.md`/bản duyệt và **vẫn còn trong git history**.
- Qdrant: 12 collection (`traffic_law_chunks` + `a1…a10`) như phiên trước — **không xoá**, eval các arm đọc trực tiếp.

## 1. Đã xong phiên 16/11 (tối)

| việc | kết quả | bằng chứng |
|---|---|---|
| **Review độc lập vòng 4 + merge PR #8** | reviewer độc lập: **0 finding chặn merge**; R2 (test chỉ canh 1/3 nút) phát hiện + đóng hẳn | `~/.herdr-orch/…/task-p9-review2/review.md`; commit `95428c7`, `38afb65` |
| **QA `p9-07` bằng trình duyệt thật** | 6/6 mục ĐẠT (login không lộ email, nút tự-thao-tác disabled, Trace JSON đủ ms/q1–q4/ngưỡng, khoá che `sk-or-…`, chuyển tab không reload + logout admin mà chat còn phiên, 412 px sáng/tối) | `artifacts/p9-07-qa/` (28 PNG) + `artifacts/p9-07/` (8 PNG) |
| **F1 a11y + hồi quy do chính F1** | `aria-disabled` + `aria-describedby` (focus được, SR đọc được lý do); **bản vá gây tràn ngang 427 px ở 412** → sửa bằng `relative` trên `<td>` → đo lại **412** | `d7ae26f`, `f8c14d2`; số đo ở `cham-tay…`/ticket `p9-07` mục 7 |
| **Font số hiệu văn bản** | `font-mono` thiếu key `mono` ⇒ render bằng font hệ thống; thêm `mono: JetBrains Mono` → computed `"JetBrains Mono", …`, face **loaded** | `tailwind.config.js`; kiểm bằng `document.fonts` |
| **Đóng vé `p9-07`** | `Status: done (16/11/2026)`, Comments có bằng chứng detector/ảnh/token + cảnh báo jsdom không có layout | `4cdbb42` |
| **Bản duyệt** | điền xong mọi ô "Bạn chốt" (đề xuất), `p9-07` = ☑ ĐẠT, ghi nợ R1/R3–R7, **bỏ mật khẩu plaintext** | `1909aba`, `7babfc6` |
| **`p10-07b` — chấm 20 câu** | 5 bộ nhãn độc lập + 2 review riêng cho Câu 13; **20/20 ô đã tick** trong `cham-tay-20-dien.md` | `artifacts/p10-07a/` |
| **Ticket mới** | `.scratch/design-tokens-a11y/issues/01-contrast-below-wcag.md` (`needs-triage`): 6 finding tương phản + `DESIGN.md` **tự mâu thuẫn** `:166` vs `:292` | vé + `f8c14d2` |
| **Dọn dẹp** | 25 worktree + 24 nhánh; lưu vết 3 worktree dirty vào `artifacts/removed-worktrees/` | `git worktree list` = 1 |

**Kết quả chấm tay 20 câu (chốt để phiên sau ghi sổ):**

- 18 `du_can_cu` · 1 `thieu_can_cu` (**Câu 20** `devset-v1-llm:30`) · 1 `trai_bang_chung` (**Câu 13** `devset-v1-compound:16`).
- **Đồng thuận với judge `glm-5.3-flash`: 18/20 = 90 %** (judge cho 20/20 `đủ căn cứ`).
- **κ vô nghĩa** (judge chỉ dùng 1 nhãn) ⇒ đừng bán "95 %/90 %" như chất lượng.
- **Câu 13**: `[9]` = Điều 63 TT 71/2025 nằm ở **Chương XI** (sửa đổi **TT 29/2024/TT-BGTVT**) ⇒ "Chương IV" là của
  TT 29/2024; Điều 14 của chính TT 71 nằm ở **Chương I**; Chương IV của TT 71 chỉ có **Điều 32–34** ⇒ mệnh đề
  *"Điều 14 TT 71 đã bị bãi bỏ"* **trái bằng chứng**. 5 bộ nhãn tự động đều trượt ca này.
- **Câu 20**: 4/4 giám khảo không-phải-judge nói `thieu_can_cu` (câu lưu ý "Điều 17 đã được sửa đổi" không có trong
  bằng chứng, chỉ gián tiếp qua nhãn `VBHN 58`).
- Tệp làm việc: `artifacts/p10-07a/cham-tay-20-dien.md` (20 khối, đã tick) · `cham-tay-20-phan-loai.md` (ma trận 5 nhãn + lý do)
  · `cham-tay-20-nhan-{judge,agent2,grader-A,B,C}.json` · review Câu 13: `~/.herdr-orch/…/task-p10-07b-cau13/review-{D,E}*.md`.

## 2. Việc tiếp theo (TODO phiên sau, theo thứ tự)

| # | Việc | Ai | Ghi chú |
|---|---|---|---|
| 1 | **Ghi Comments `p10-07b`** (mẫu số 20, 18/20, 2 ca lệch + lý do) rồi nâng `Faithfulness` → `đã đo` **kèm cảnh báo κ** và `Status: done` | agent | 20 ô đã tick sẵn; ngưỡng 70 % đã đạt (90 %) |
| 2 | Sinh lại registry + `p10-11` (refresh registry, `PLAN.md` 5 chỗ sai) | agent | cần chủ dự án cho phép sửa `PLAN.md` |
| 3 | **Ticket lỗi trả lời** cho `compound:16` (sai quy chiếu văn bản: bãi bỏ của TT 29/2024 gán cho TT 71) | agent | `citation_check` **không** bắt được vì số "Điều 14" có thật trong chunk |
| 4 | **P1 — thêm ngữ cảnh chương vào tiêu đề chunk**: `Điều 63 TT 71/2025 (Chương XI — sửa đổi TT 29/2024/TT-BGTVT)` | agent | sửa gốc cho cả `compound:16` và `devset-v1:59`; chống judge trượt lại |
| 5 | `p9-08`: `docs/note/step-by-step-cf-domain.md` §7 + `HANDOFF.md` §2.2 (đường dẫn `/admin/`) | agent | `AGENTS.md` cấm tự sửa ⇒ cần lệnh rõ |
| 6 | **Chủ dự án ký** khối "Chữ ký" bản duyệt | **chủ dự án** | mục 2–5 hiện vẫn là **đề xuất**, chưa phải phán quyết |
| 7 | **Rotate mật khẩu admin**; tuỳ chọn `git filter-repo` xoá khỏi history | **chủ dự án** | mật khẩu cũ vẫn nằm trong history các commit cũ |
| 8 | `R1` a11y: hiện lý do khoá nút cho người dùng **bàn phím chỉ nhìn**/cảm ứng, hay chấp nhận nợ | **chủ dự án** | hiện chỉ screen reader đọc được |
| 9 | Triage `design-tokens-a11y/01` (6 finding tương phản) | **chủ dự án** | token đã chốt trong `DESIGN.md` ⇒ không tự sửa |
| 10 | Xoá nhánh remote `p9/integration`, `p10/integration`; nhánh local `p8/05-container-deploy` nếu P8 xong | agent | cần chủ dự án bảo (remote delete) |

## 3. Số cũ cần nhớ (đừng đo lại)

- Model: `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`, judge faithfulness `z-ai/glm-5.3-flash`, Jev `typesafe/jev-1.14-20261014`.
- Grid chunking (dev 255 câu, `--drop-gold`, N=10, `b2`): `A0` 0,4667 · `A1` 0,5216 · `A2` 0,4608 · **`A3` 0,6216** ·
  `A3b` 0,6059 · `A4` 0,4608 · `A5`/`A6` 0,4431 · `A7` 0,4647 · `A8` 0,4353 (đơn vị parent) · `A9` 0,5275 ·
  **`A10` 0,4275 (kết quả âm)**. Sau Holm: 18/55 cặp có phán quyết; **A9 = 0 phán quyết** (raw p 0,002 → Holm 0,074).
- Đọc số: chỉ `p Holm < 0,05` (ADR-0032 A11); CI95 là số **thô**; cặp RQ1–RQ3 là **hậu định**.
- Faithfulness: 100 câu, judge `glm-5.3-flash`, 92/92 `đủ căn cứ`, **$0,093**; nay có thêm chấm tay 20 câu (18/20 khớp judge).
- Chi phí tích luỹ ≈ **$0,55** (P8 $0,113 · P9 $0 · P10 $0,4417). Phiên này **$0** cho eval.

## 4. Bẫy phiên này (bổ sung cho các bẫy cũ)

- **Cache `index.html` đánh lừa khi test tay**: sau rebuild, trình duyệt vẫn tải CSS/JS cũ (`index-C0brR_7S.css` thay vì
  bản mới) và bạn sẽ kết luận sai là "sửa không ăn". Đo bằng `document.styleSheets` trước khi tin, và **hard reload**.
- **jsdom không có layout** ⇒ mọi ca tràn ngang/phải đo bằng trình duyệt thật; đừng viết test jsdom rồi coi là canh.
  Ca cụ thể: 3 span `sr-only` là `position:absolute`, ô `<td>` `static` ⇒ thoát khung `overflow-x-auto` ⇒ `scrollWidth` 839.
- **`documentElement.scrollWidth` ≠ `document.body.scrollWidth`**: đo cái đầu mới đúng chuyện cuộn trang.
- **Model id phải tra thật**, đừng đoán: `~/.pi/agent/models-store.json` (provider `opencode-go`) chỉ có
  `deepseek-v4-pro`, `deepseek-v4.1-flash`, `glm-5.3`, `glm-5.3-flash`, `glm-5.2`, `qwen4-max`, `gpt-6-luna`,
  `muse-spark-1.3-contributor`, `kimi-k3.1-pro`… **không có** `deepseek-v4.1-max`.
- **Đừng để model sinh tự chấm bài mình**: `deepseek-v4.1-flash` = model sinh 20 câu trả lời; nó trùng `grader-A`
  **20/20** ⇒ 3 cái tên chỉ là 2 quan điểm.
- **Judge 1 nhãn ⇒ κ = 0**: đừng dùng "% đồng thuận" làm thước đo chất lượng khi judge không có phương sai.
- **Tra "của Chương IV" phải xem chương của điều bãi bỏ**, không phải chương của văn bản: văn bản sửa đổi nào cũng
  có Chương IV riêng.
- Khi tra chương bằng `awk`/`sed` theo dải dòng: **đừng để dải tràn qua tiêu đề chương kế tiếp** (tôi đã đọc sai
  "Chương IV = Điều 32–35", thực tế **Điều 32–34**; Điều 35 thuộc Chương V).

## 5. Tệp quan trọng

- Bản duyệt: `.scratch/APPROVAL-2026-11-16.md` (đã commit; chữ ký còn trống)
- Vé: `.scratch/p9-admin-app/issues/` (8 vé) · `.scratch/p10-evaluation/issues/` (15 vé) · `.scratch/design-tokens-a11y/issues/01…`
- ADR: `docs/adr/0032-…` (**A1–A11**, A9 = luật faithfulness) · `0033-…` (B1–B13) · `0008` (addendum phiên quản trị) · `0030` (Jev mặc định)
- Kết quả: `docs/research/{rq4-ma-tran.md,bang-quyet-dinh-rq.md,metrics.md,faithfulness-100.md}`
- Chấm tay: `artifacts/p10-07a/` (gitignored) — `cham-tay-20-dien.md` là tệp đã tick
- Báo cáo agent (ngoài repo): `~/.herdr-orch/vn-traffic-law-bot/task-{p9-review2,p10-07b-agent2,p10-07b-2graders,p10-07b-cau13,p9-07-qa}/`

## 6. Lệnh vận hành

```bash
# stack (image p9 = main về mặt chức năng; chạy từ repo gốc)
TAG=dev make up          # dựng/refresh; make down để tắt (giữ volume)
# muốn bản p9 có /admin/: build image rồi up
COMPOSE_PROJECT_NAME=vn-traffic-law-bot TAG=p9 docker compose build web web-admin \
  && COMPOSE_PROJECT_NAME=vn-traffic-law-bot TAG=p9 docker compose up -d --wait web web-admin
# frontend (node_modules đã bị xoá cùng worktree)
cd frontend && npm ci && npx vitest run && npx tsc --noEmit && npm run build
# backend
uv run --extra dev ruff check .
uv run --extra dev pytest -q -m pg      # ~35 s
# eval đọc artifact/Qdrant có sẵn (không tốn API)
uv run python scripts/export_metrics.py --date 2026-11-16 --table
```

## 7. Skill nên gọi

`herdr-orch` (điều phối peer: lease `~/.herdr-orch/`) · `test-audit` (trước khi viết/sửa test) ·
`code-review` + **reviewer độc lập cho mỗi PR** (`MEMORY.md:90`) · `impeccable` (UI) · `typesafe-ai` nếu đụng Jev.

## 8. Quyết định đã chốt (không tự đổi)

- Đánh giá: **12 nhóm** metric (ADR-0032), **12 cấu hình** chunking (ADR-0033), mẫu số **255/334/237** (`--drop-gold`).
- Holm riêng từng metric × từng ngân sách; nhãn chỉ khi **p Holm < 0,05** (A11); CI thô.
- **Faithfulness `đã đo` cần chủ dự án chấm chéo** (A9); hợp lệ vì 20 ô đã có; **κ vô nghĩa** ⇒ ghi cảnh báo, không bán số.
- Phiên quản trị: cookie riêng `path=/api/admin`, 8 giờ, claim `typ`; app `/admin/` tách khỏi chat; chat **không** có lối vào quản trị (vé p9-04, có test canh).
- `p9-07` = `done` (duyệt 16/11); nợ R1/R3–R7 ghi trong bản duyệt.

## 9. Còn chờ chủ dự án

Ký bản duyệt · rotate mật khẩu admin · quyết `R1` (hiện lý do cho người dùng bàn phím) · triage `design-tokens-a11y/01` ·
cho phép sửa `PLAN.md` + `cf-domain` §7 + `HANDOFF.md` §2.2 (p10-11, p9-08) · xoá nhánh remote `p9`/`p10` + nhánh `p8/05`.
