# traffic-law-chatbot — Agent Guide

## Working rules

- Sử dụng `uv` để quản lý dependencies, `ruff` để linter, `pytest` để test.
- Khi chạy các scripts / command có workload nặng, luôn tự kiểm tra xem máy đang sử dụng là Ubuntu hay Arch (Omarchy). Nếu là Ubuntu thì không được chạy các scripts / command có workload nặng. Còn nếu là Arch thì có thể chạy.

## Docs

- `CONTEXT.md`: thuật ngữ (glossary). Dùng đúng thuật ngữ khi đặt tên issue, test, code.
- `PLAN.md`: RQ, bảng ablation, các giai đoạn P0–P5, mốc freeze 31/10/2026.
- `docs/adr/`: quyết định đã chốt. Nếu thấy mâu thuẫn thì nêu rõ, không âm thầm override.
- `docs/corpus/candidates.md`: danh sách văn bản; chỉ ingest văn bản đã được đánh dấu ✅.
- `MEMORY.md`: bài học và quy ước. Đọc khi bắt đầu phiên; thêm vào ngay khi rút ra một bài học mới (không ghi lịch sử phiên).

## Reference (read-only)

- `reference/`: hai repo clone dùng để tham khảo; không sửa và không import trực tiếp.
- `~/coding/VinaLawRAG/VinaLawRAG`: **không sửa**. Đọc code trên nhánh `main` bằng `git -C ~/coding/VinaLawRAG/VinaLawRAG show main:<path>`.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Five canonical triage roles, label strings kept as-is (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: root `CONTEXT.md` + `docs/adr/`. See `docs/agents/domain.md`.
