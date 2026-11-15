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
| `.agents/skills/impeccable/scripts/bin/` | Binary engine ~21MB — **gitignore**, launcher tự tải lại vào `~/.impeccable/bin` khi thiếu |
| `PRODUCT.md`, `DESIGN.md` | Context dự án do `init` / `document` sinh ra — **commit vào repo** |
| `.impeccable/` | State runtime (config, screenshot, critique), chỉ xuất hiện sau lần dùng đầu |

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

`update` tự ghi hook manifest cho harness có mặt trên máy (đã từng sinh `.codex/hooks.json` dù repo này
không dùng Codex) — xoá file thừa hoặc thêm `--no-hooks` nếu không muốn hook tự chạy detector sau mỗi lần sửa file.
Sau mỗi lần cập nhật, đọc `git status` để xem file skill nào mới và commit kèm.
