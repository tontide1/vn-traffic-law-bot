# HANDOFF — 18/11/2026 — vai `super_admin` đã merge (`7623c75`); K11 xong trừ K11-3 (hoãn) và K11-7 (chữ ký); freeze 20/11 còn 2 ngày

Phiên trước: `git show 7babfc6:HANDOFF.md` (16/11). Đọc `AGENTS.md` trước.
Máy: **Arch (Omarchy), GTX 1660S** — được chạy workload nặng; chỉ một job nhúng tại một thời điểm (6 GB VRAM).

## 0. Trạng thái git + máy (đọc kỹ, 4 bẫy)

- `main` = **`7623c75`**, **ngang `origin/main`** (đã push). Phiên này đẩy **10 commit**:
  5 K11 (`b79d287`, `b95d061`, `c701f06`, `aa1e3e`, `7db0df3`) + 4 super-admin (`6e931a2`, `067331d`, `735d881`, `f41b308`)
  + merge commit `7623c75`.
- Nhánh `feat/super-admin-roles` @ `f41b308` **đã merge, còn local** (xoá được). `p8/05-container-deploy` vẫn chưa merge.
- **Uncommitted của chủ dự án — không tự xoá/sửa** (3 mục, giữ nguyên suốt phiên):
  `.scratch/p4-answer-product/issues/17-s1-….md` · `docs/adr/0020-….md` (đều `M`) · `.scratch/p3-retrieval-seam/issues/19-….md` (`??`).
  `docs/note/step-by-step-cf-domain.md` **nay đã track** (K11-5) — không còn là tệp untracked.
- `frontend/node_modules` **có sẵn** ⇒ chạy thẳng `cd frontend && npx vitest run`; chỉ `npm ci` khi vắng.
- **Stack đang chạy CHỈ 3 service** `api` · `postgres` · `qdrant` (healthy, dựng lại ~1 h trước). `web`/`web-admin` **không chạy**.
  Image `traffic-law-api:p9` build **16/11 02:07** ⇒ **chưa có code super-admin**; DB thì đã áp `006`.
  ⇒ Muốn thấy phân vai trên stack thật: **rebuild image rồi `up`** (migration tự chạy ở `api/app.py:140`).
- **DB dev đã ở migration `006`**: `admin@example.vn` = `super_admin`, `is_admin=t`, `locked=f`. Nguyên nhân: `pytest -m pg`
  dùng `dsn_from_env()` trỏ **vào chính Postgres dev** (`tests/test_db_corpus.py:38-48`) và test migration gọi `migrate()` thật.
- Tài khoản admin: `admin@example.vn`, mật khẩu **không ghi trong tài liệu**.
  **Vẫn cần rotate một lần**: chuỗi cũ từng nằm plaintext và **còn trong git history**.
- Qdrant: 12 collection (`traffic_law_chunks` + `a1…a10`) — **không xoá**, eval đọc trực tiếp.

## 1. Đã xong phiên 17/11 tối → 18/11 sáng

| việc | kết quả | bằng chứng |
|---|---|---|
| **K11-1** `p10-07b` | Comments (mẫu số 20, 18/20, 2 ca lệch) + `Faithfulness` → `đã đo` **kèm cảnh báo κ**; `Status: done` | `b95d061`; `docs/research/faithfulness-100.md` |
| **K11-2** vé lỗi trả lời | dir mới `.scratch/answer-legal-reference/`: `01` (`compound:16`, `ready-for-agent`) · `02` (`llm:30`, `ready-for-agent`) · `03` (ngữ cảnh chương, `ready-for-human`) | `c701f06` |
| **K11-4** `p10-11` | `PLAN.md` sửa **8 chỗ** (12 cấu hình chunking, 12 nhóm metric, ADR-0032/0033); registry sinh lại 2 lần byte-identical | `aa1e3e` |
| **K11-5** `p9-08` | `cf-domain` §7: UI quản trị ở `/admin/`, Access **bắt buộc** `api/admin*`, **tuỳ chọn** `admin*`; tệp nay được track | `7db0df3` |
| **K11-6 → `p9/09`** phân vai | `role` (`user`/`admin`/`super_admin`) + migration `006` backfill; `require_super_admin` 403 trên **5** endpoint ghi; guard "super_admin cuối cùng" **và** lệnh ghi trong **cùng** transaction (`FOR UPDATE` giữ tới commit); UI ẩn nút ghi với `admin`, ẩn nút dòng của chính mình (đóng nợ `R1`); ADR-0034; SQL cửa thoát trong `deploy/README.md` | `6e931a2`…`f41b308`, merge `7623c75` |
| **Review độc lập 2 vòng** | vòng 1: 2 MAJOR thật (**F1** session thiếu `role` ⇒ admin chỉ đọc thấy form khoá; **F2** `FOR UPDATE` nhả trước khi ghi) + 5 minor — đã sửa hết; vòng 2: **pass**, mutation tự làm: bỏ guard ⇒ test đỏ, bỏ `role` ⇒ 4 test đỏ | `~/.herdr-orch/vn-traffic-law-bot/task-super-admin/{dev.md,review.md,task.md}` |
| **Kiểm cuối (tôi tự chạy)** | `ruff` sạch · `pytest -q -m pg` **60 passed** · `vitest` **42 passed** · `tsc` 0 lỗi · cây HEAD **giống hệt** cây nhánh đã review | 18/11 |
| **Bản duyệt + TODO** | dòng nợ `R1` đóng, `TODO` tick `K11-6` | trong `7623c75` |

**Known gap đã ghi vào `p9/09` (không giấu):** race *hai super_admin xoá/khoá nhau đồng thời* **không có test tái hiện**
(cần 2 connection) — chỉ chứng minh bằng đọc code; và test migration đột biến schema DB chung (chỉ an toàn khi chạy tuần tự,
repo **không** cài `pytest-xdist`).

## 2. Việc tiếp theo (theo thứ tự)

| # | Việc | Ai | Ghi chú |
|---|---|---|---|
| 1 | **K11-7: ký khối "Chữ ký"** bản duyệt `.scratch/APPROVAL-2026-11-16.md` | **chủ dự án** | mục 2–5 vẫn là **đề xuất**, chưa phải phán quyết |
| 2 | **Rebuild + up stack** để phân vai chạy thật (`web`, `web-admin` đang tắt; image `p9` cũ) | agent | migration `006` tự chạy lúc khởi động |
| 3 | **Rotate mật khẩu admin** (`make seed-admin`); tuỳ chọn `git filter-repo` | **chủ dự án** | mật khẩu cũ còn trong git history |
| 4 | Triage vé `design-tokens-a11y/01` (6 finding tương phản + `DESIGN.md` tự mâu thuẫn) | **chủ dự án** | token đã chốt ⇒ không tự sửa |
| 5 | **Sau freeze 20/11**: `K11-3`/vé `03` — ngữ cảnh chương tới chỗ model đọc | agent | tầng A đổi `prompt_sha256` ⇒ đo lại ≈ $0,1; tầng B cần addendum ADR + re-embed GPU |
| 6 | **Sau freeze**: vé `answer-legal-reference/01` (sai quy chiếu văn bản) và `02` (lưu ý vô căn cứ) | agent | cả hai `ready-for-agent`; không chạm prompt trước freeze |
| 7 | Chương RQ1/RQ2/RQ4 (`K4-1..3`), video 5–6 phút (`K0-5`) | agent | hoãn tới sau MVP; RQ3 đã có |
| 8 | Dọn nhánh: remote `p9/integration`, `p10/integration`; local `feat/super-admin-roles` (đã merge), `p8/05` (chưa merge) | agent | xoá remote cần chủ dự án bảo |

## 3. Số cũ cần nhớ (đừng đo lại)

- Model: `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`, judge `z-ai/glm-5.3-flash`, Jev `typesafe/jev-1.14-20261014`.
- Grid chunking (dev 255 câu, `--drop-gold`, N=10, `b2`): `A0` 0,4667 · `A1` 0,5216 · `A2` 0,4608 · **`A3` 0,6216** ·
  `A3b` 0,6059 · `A4` 0,4608 · `A5`/`A6` 0,4431 · `A7` 0,4647 · `A8` 0,4353 · `A9` 0,5275 · **`A10` 0,4275 (âm)**.
  Sau Holm: 18/55 cặp có phán quyết; **A9 = 0 phán quyết** (raw p 0,002 → Holm 0,074). Chỉ đọc `p Holm < 0,05` (ADR-0032 A11).
- Faithfulness: 100 câu, judge 92/92 `đủ căn cứ`, **$0,093**; chấm tay 20 câu **18/20 = 90 %** khớp judge, **κ vô nghĩa**
  (judge 1 nhãn) ⇒ **không bán con số này như chất lượng**.
- Chi phí tích luỹ ≈ **$0,55**. Phiên này **$0** (không chạy eval).
- Sản phẩm đang chạy: xếp lại mặc định **Jev `rjs3a`**; cổng Jev `Q1` tắt (1,01), `Q2` 0,90, `Q4` 0,7
  (`src/traffic_law_chatbot/answer/jev.py:105-109`). Gold R@10 0,8000 → **0,8825**, MRR 0,3797 → **0,4630** (p=0,000).

## 4. Bẫy phiên này (bổ sung cho bẫy cũ)

- **`pytest -m pg` ghi vào DB dev thật**: `tests/test_db_corpus.py:38-48` lấy `dsn_from_env()` = chính Postgres của stack.
  Test migration `006` còn `ALTER TABLE accounts DROP COLUMN role` rồi `migrate()` lại. Đó là lý do DB dev đã lên `006`
  trong khi image `api` vẫn bản cũ — **đừng suy ra "đã deploy" từ việc DB có migration**.
- **Image `TAG=p9` build 16/11 02:07**: đọc `docker image inspect … --format '{{.Created}}'` trước khi tin stack đang chạy
  code mới. `docker compose ps` chỉ thấy 3 service ⇒ `web`/`web-admin` chưa dựng.
- **Test "xanh" không có nghĩa là đã canh**: reviewer vòng 1 chỉ ra 3 test xanh mà bỏ guard vẫn xanh (self-guard chặn
  trước nhánh "cuối cùng"; test migration chạy SQL tay; test UI tự stub `role` mà API không trả). Sửa bằng **mutation**
  rồi mới tin.
- **Default trong UI là lỗ hổng im lặng**: `role = "super_admin"` làm admin chỉ đọc thấy form ghi. Mọi default quyền phải
  **fail-safe** (`admin`) và có test render **không truyền prop**.
- (cũ, vẫn đúng) Cache `index.html` đánh lừa khi test tay sau rebuild — đo `document.styleSheets` rồi hard reload.
- (cũ) jsdom **không có layout** ⇒ ca tràn ngang phải đo bằng trình duyệt thật; đo `documentElement.scrollWidth`.
- (cũ) Model id phải tra thật (`~/.pi/agent/models-store.json`, provider `opencode-go`), đừng đoán.
- (cũ) Đừng để model sinh tự chấm bài mình; judge 1 nhãn ⇒ κ = 0.
- (cũ) Tra "của Chương IV" phải xem chương của **điều bãi bỏ**, không phải chương của văn bản; đừng để dải `awk`/`sed`
  tràn qua tiêu đề chương kế tiếp.

## 5. Tệp quan trọng

- Bản duyệt: `.scratch/APPROVAL-2026-11-16.md` (chữ ký còn trống)
- Vé: `.scratch/p9-admin-app/issues/09-super-admin-roles.md` (`done`, có known gap) · `08-docs-admin-path.md` (`done`) ·
  `.scratch/answer-legal-reference/issues/01…03` · `.scratch/p10-evaluation/issues/11-…` (`done`) · `design-tokens-a11y/01`
- ADR: `0034` (vai quản trị) · `0032` (A1–A11) · `0033` (B1–B13) · `0030` (Jev mặc định) · `0020` (addendum S3a)
- Code chính: `db/migrations/006_admin_roles.sql` · `api/admin.py` (`require_super_admin`, guard cùng transaction) ·
  `db/app.py` (`set_admin`/`create_account` giữ bất biến `role <> 'user' ⇔ is_admin`) · `frontend/src/admin/components/AdminTabs.tsx`
- Số liệu: `docs/research/{metrics.md,faithfulness-100.md,chuong-rq3.md,…}`; chấm tay `artifacts/p10-07a/` (gitignored)
- Báo cáo agent (ngoài repo): `~/.herdr-orch/vn-traffic-law-bot/task-super-admin/`

## 6. Lệnh vận hành

```bash
# backend
uv run --extra dev ruff check .
uv run --extra dev pytest -q -m pg        # ~34 s, 60 passed — LƯU Ý: ghi vào DB dev
# frontend (node_modules có sẵn)
cd frontend && npx vitest run && npx tsc --noEmit
# stack: rebuild để có code super-admin (web/web-admin đang tắt)
COMPOSE_PROJECT_NAME=vn-traffic-law-bot TAG=dev docker compose build api web web-admin \
  && COMPOSE_PROJECT_NAME=vn-traffic-law-bot TAG=dev docker compose up -d --wait
# eval đọc artifact/Qdrant có sẵn (không tốn API)
uv run python scripts/export_metrics.py --date 2026-11-18 --table
```

## 7. Skill nên gọi

`herdr-orch` (điều phối peer: lease `~/.herdr-orch/`) · `test-audit` (trước khi viết/sửa test) ·
`code-review` + **reviewer độc lập cho mỗi PR** (`MEMORY.md:92`) · `impeccable` (UI) · `typesafe-ai` nếu đụng Jev.

## 8. Quyết định đã chốt (không tự đổi)

- **Phân vai (18/11, ADR-0034)**: `super_admin` toàn quyền · `admin` **chỉ đọc** · `user` như cũ. Chỉ `super_admin` đổi
  được khoá OpenRouter. Không xoá/khoá/hạ vai **super_admin cuối cùng**; cửa thoát khẩn cấp bằng SQL trong
  `deploy/README.md` (không cần restart phiên). `is_admin` giữ nghĩa "được vào `/admin`".
- Đánh giá: **12 nhóm** metric (ADR-0032), **12 cấu hình** chunking (ADR-0033), mẫu số **255/334/237** (`--drop-gold`).
- Holm riêng từng metric × từng ngân sách; nhãn chỉ khi **p Holm < 0,05**; CI95 là số thô; cặp RQ1–RQ3 là hậu định.
- **Không đổi corpus/prompt trước freeze 20/11** (chunk header chương làm đổi `config_hash` ⇒ re-embed GPU + ADR).
- Phiên quản trị: cookie riêng `path=/api/admin`, 8 giờ, claim `typ`; app `/admin/` tách khỏi chat.

## 9. Còn chờ chủ dự án

Ký bản duyệt (`K11-7`) · rotate mật khẩu admin · triage `design-tokens-a11y/01` · cho phép xoá nhánh remote `p9`/`p10`
và nhánh local `feat/super-admin-roles`, `p8/05` · quyết `K11-3` sau freeze (đo lại $0,1 + addendum ADR).
