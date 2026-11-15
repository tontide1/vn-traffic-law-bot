# GUIDE_IMPECCABLE — design skill dùng chung cho mọi agent

[Impeccable](https://impeccable.style/docs) 4.9 (CLI 4.9.1, nội dung skill 4.9.0, engine 0.1.23; Apache-2.0): từ vựng thiết kế cho coding agent
(`polish`, `bolder`, `quieter`…), review (`critique`, `audit`) và detector chống "AI slop" —
62 rule tất định, không gọi LLM, không cần API key.

**Chỉ áp dụng cho UI.** Repo này phần UI là `frontend/` (Vite + React + Tailwind).
Backend `src/traffic_law_chatbot/`, eval, corpus: không liên quan.

## Vị trí file

| Đường dẫn | Vai trò |
|---|---|
| `.agents/skills/impeccable/` | Bản cài **duy nhất**; OpenCode, pi, omp, agy đều đọc skill từ `.agents/skills/` |
| `.opencode/commands/impeccable.md` | Slash command `/impeccable` (OpenCode) |
| `.pi/extensions/impeccable-hook.ts` | Hook tự động cho **pi**: sau mỗi `edit`/`write` lên file UI trong repo thì chạy detector và chèn finding vào kết quả tool (xem mục Hook tự động) |
| `frontend/.impeccable/live/config.json` | Cấu hình **live mode** (app root = `frontend/`): inject target `index.html`, `cspChecked: true` — **commit** |
| `.agents/skills/impeccable/scripts/bin/` | Binary engine ~21MB — **gitignore**, launcher tự tải lại vào `~/.impeccable/bin` khi thiếu |
| `PRODUCT.md`, `DESIGN.md` | Context dự án do `init` / `document` sinh ra — **commit vào repo** |
| `.impeccable/` | State runtime: `config.json`, `surfaces/`, `design.json`, `live/config.json`, `critique/ignore.md` **commit**; `config.local.json`, `hook.cache.json`, `questions/ mocks/ review/` là local, đã ignore |

## Setup một lần cho project

Chạy trong agent (OpenCode: `/impeccable init`; harness khác gọi skill theo cú pháp của nó):

```
/impeccable init        # hỏi vài câu về sản phẩm/người dùng → PRODUCT.md
/impeccable document    # tuỳ chọn: chốt visual system hiện có → DESIGN.md
```

Mọi lệnh sau đó đều đọc `PRODUCT.md` trước khi làm, nên **đừng sửa UI khi chưa có file này**.

## Workflow

1. **Chọn mục tiêu hẹp** — một component hoặc một section, không phải cả trang.
2. **Chọn động từ**, đừng mô tả mơ hồ ("làm cho đẹp hơn" → agent tự đoán).
3. **Đọc finding → sửa → chạy lại detector.**
4. **Chỉ nhận "done"** khi detector sạch, hoặc từng finding còn lại có lý do ghi rõ.

| Nhóm | Lệnh | Dùng khi |
|---|---|---|
| Plan | `shape` | Thiết kế UX trước khi viết code |
| Review | `critique`, `audit` | Chấm điểm UX / báo cáo kỹ thuật (a11y, perf, responsive), xếp P0–P3 |
| Finish | `polish`, `harden`, `adapt`, `clarify`, `optimize`, `onboard` | Lượt cuối trước khi ship; edge case, i18n, màn nhỏ, copy, empty state |
| Steer | `bolder`, `quieter`, `distill`, `colorize`, `typeset`, `layout`, `animate`, `delight`, `overdrive` | Đổi gu cụ thể trên một mục tiêu |
| System | `document`, `extract` | Ghi lại design system, gom pattern lặp |
| Live | `live`, `generate` | Chọn element trên dev server và đổi variant tại chỗ |

## Detector — chạy được không cần agent

```bash
B=.agents/skills/impeccable/scripts/impeccable

$B detect frontend/src          # file nguồn: chỉ rule pattern (nhanh, quét được trong CI)
$B detect --list-rules          # toàn bộ rule + id
$B detect --json frontend/src   # output máy đọc

# Rule cần trang đã render (tương phản, chữ quá nhỏ…) chỉ chạy khi quét URL:
cd frontend && npm run dev
$B detect http://localhost:5173
```

Exit code: `2` = có finding, `1` = không quét được mục tiêu, `0` = sạch.
Tắt một rule cho một file: `<!-- impeccable-disable <rule-id>: <lý do> -->`; tha cho brand font:
`$B ignores add-value overused-font Inter --reason "Brand font"`.

## Quy tắc cho agent

- Chỉ sửa trong `frontend/`. Không đụng `src/`, `tests/`, `.venv/`, `reference/`.
- Đọc `PRODUCT.md` + `DESIGN.md` trước; không tự phát minh design system mới.
- Sửa xong UI: chạy `detect` trên thư mục vừa sửa và trích finding vào báo cáo.
- Không commit `scripts/bin/`; không thêm dependency npm cho một hiệu ứng.
- `live` chỉ dùng trên checkout local + dev server, không inject vào site đã deploy.

## Cập nhật

Từ 4.9, `update` tự nhận diện thư mục cài (ở đây là `.agents/`) và cập nhật tại chỗ — không còn `--providers`
của bản 4.8, không phải `mv` từ `.agent/` sang `.agents/` nữa:

```bash
npx impeccable@latest update --scope=project   # cập nhật skill + engine, in luôn kết quả doctor
npx impeccable@latest doctor                   # soi drift giữa artifact và version đang cài
```

`update` tự ghi hook manifest cho harness có mặt trên máy (đã thấy nó sinh `.codex/hooks.json`) — thêm `--no-hooks`,
hoặc xoá manifest thừa nếu harness đó không dùng. Sau mỗi lần cập nhật, đọc `git status` để xem file skill nào mới
và commit kèm.

## Hook tự động

`npx impeccable hooks on` chỉ wire được manifest cho `.claude`, `.codex`, `.cursor`, `.github`, `.grok`, `.gemini`
(xem `scripts/impeccable hooks status`), **không có pi hay OpenCode**. Repo này dùng pi nên hook được bridge bằng
`.pi/extensions/impeccable-hook.ts`: bắt event `tool_result` của pi, lọc file UI trong repo, chạy
`scripts/impeccable detect --json <file>` rồi append finding vào chính kết quả tool mà model đọc.

- Chỉ chạy khi tool là `edit`/`write`, file nằm **trong** repo và có đuôi UI
  (`.css/.scss/.sass/.less/.html/.htm/.tsx/.jsx/.vue/.svelte/.astro/.mdx`).
- Đo trên `frontend/src/index.css`: ~30ms/lần sửa; timeout 5s; mọi lỗi (thiếu launcher, JSON hỏng) đều bỏ qua im lặng.
- Dedupe theo phiên (`file|rule|line`), tối đa 5 finding mỗi lần báo; sửa dòng làm finding báo lại.
- Extension project-local chỉ load sau khi project được pi trust. Muốn tắt: xoá file, hoặc chạy pi với `-ne`.

Kiểm tra lại sau khi sửa extension — tạo một file CSS trong `frontend/src/` có đủ `border-left` + `border-radius` + `padding`
(pattern rule `side-tab`), cho một phiên pi thật sửa file đó, rồi soi stream:

```bash
printf '.hl { border-left: 3px solid #60A5FA; border-radius: 8px; padding: 8px; }\n' > frontend/src/_hook-check.css
pi --no-session --mode json -t edit,read \
   -p "Use the edit tool once: add '/* checked */' at the top of frontend/src/_hook-check.css" --model <model> \
   | grep impeccable
rm frontend/src/_hook-check.css
```

Kỳ vọng: finding `[impeccable]` xuất hiện trong kết quả tool; sửa lại cùng file lần hai thì không xuất hiện lại (dedupe),
file Python hay file ngoài repo thì không chạy.

## Live mode

Đã setup sẵn: `frontend/.impeccable/live/config.json` — `files: ["index.html"]`, `insertBefore: </body>`,
`commentSyntax: html`, `cspChecked: true` (repo **không có CSP** ở cả Vite dev và `deploy/nginx.conf`, nên
không phải sửa gì thêm). Live tự resolve app root là `frontend/` (có `vite.config.ts`) và vẫn đọc
`PRODUCT.md` + `DESIGN.md` ở repo root.

```bash
B=.agents/skills/impeccable/scripts/impeccable
cd frontend && npm run dev                     # dev server, mặc định http://localhost:5173
cd .. && $B live --allow-missing-context --dev-url   # helper 8400 + inject tạm vào index.html
$B live-poll                                  # vòng poll, mặc định timeout 600s
$B live-server stop                           # xong: gỡ inject, dừng helper
```

Luồng cho người dùng: mở `http://localhost:5173` → bật **Pick** (crosshair ở thanh dưới) → bấm vào element →
nói muốn đổi gì → **Go**. Bar ở đáy trang sáng là đang nối helper, mờ + chấm vàng là không có `live-poll` nào chạy.

Lưu ý:

- Khi live chạy, `frontend/index.html` bị chèn một block có marker `impeccable-live-start/end`; `live-server stop`
  gỡ nó, nên đừng commit file này lúc đang chạy live.
- File runtime (`roots.json`, `live/sessions/`, `live/previews/`, …) đã được engine tự ignore trong
  `frontend/.gitignore`; chỉ `live/config.json` là commit.
- Live chỉ dùng trên checkout local + dev server, không inject vào bản đã deploy.
