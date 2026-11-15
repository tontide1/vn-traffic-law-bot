# traffic-law-chatbot — Agent Guide

## Working rules
- Không đọc `.env` !
- Sử dụng `uv` để quản lý dependencies, `ruff` để linter, `pytest` để test.
- Comment chỉ ghi điều code không tự nói được: lý do (why), ràng buộc ngoài, gotcha, tham chiếu ADR/ticket/điều luật, docstring API công khai, `ponytail:`. Cái gì diễn đạt được bằng tên, type, test hay luồng đơn giản thì để code nói; giải thích dài đưa vào docs/ticket. Comment thừa ngoài phạm vi task: báo lại, không tự sửa.
- Test chỉ viết cho hợp đồng quan trọng, mỗi hợp đồng một test ở biên mạnh nhất; không viết unit test cho từng hàm. Trường hợp biên chưa test ghi vào Comments ticket. `MEMORY.md` chỉ ghi bài học dùng lại được. CI chạy bộ test sẵn có, không viết test riêng cho CI.
- **Test xanh không có nghĩa là đã canh.** Đừng lấy `pytest` passed làm bằng chứng: chạy lệnh thật và đọc output thật (stdout/stderr/mã thoát), thử nhiều trường hợp biên và ca xấu (tham số rỗng, thừa dấu, trùng tên, cờ ngoài ngữ cảnh), rồi kiểm cả thứ phải **không** đổi. Sửa hành vi thì mutation một chỗ trong code (hoặc hoàn nguyên bản vá) để thấy test đỏ — test vẫn xanh sau mutation là test chưa canh gì.
- Khi chạy các scripts / command có workload nặng, luôn tự kiểm tra xem máy đang sử dụng là Ubuntu hay Arch (Omarchy). Nếu là Ubuntu thì không được chạy các scripts / command có workload nặng. Còn nếu là Arch thì có thể chạy.
- Khi cần đọc, giao việc hoặc nhận/trả lời message giữa các agent ở pane Herdr khác, luôn dùng skill `herdr-orch` hoặc `herdr-app-orch` (`/herdr-orch` or `/herdr-app-orch`)

## Docs

- `HANDOFF.md` (nếu có): trạng thái phiên gần nhất và việc tiếp theo. **Đọc đầu tiên, đọc xong giữ nguyên — không `rm`, không tự sửa.** Chỉ khi chủ dự án bảo "chuyển phiên" mới viết lại: xoá các mục đã làm xong, giữ và cập nhật TODO cho phiên sau.
- `CONTEXT.md`: thuật ngữ (glossary). Dùng đúng thuật ngữ khi đặt tên issue, test, code.
- `PLAN.md`: RQ, bảng ablation, các giai đoạn P0–P6, mốc freeze 20/11/2026.
- `docs/adr/`: quyết định đã chốt. Nếu thấy mâu thuẫn thì nêu rõ, không âm thầm override.
- `docs/corpus/candidates.md`: danh sách văn bản; chỉ ingest văn bản đã được đánh dấu.
- `MEMORY.md`: bài học và quy ước. Đọc khi bắt đầu phiên; thêm vào ngay khi rút ra một bài học mới (không ghi lịch sử phiên).
- `docs/guide/GUIDE_IMPECCABLE.md`: workflow skill thiết kế `impeccable` cho `frontend/` (init, lệnh, detector, cập nhật). Đọc trước khi sửa UI.

## Reference (read-only)

- `reference/`: hai repo clone chỉ để đọc, mượn ý tưởng rồi đề xuất phương án tốt hơn cho dự án này; không sửa, không import, không port code.
- `~/coding/VinaLawRAG/VinaLawRAG`: **không sửa**. Đọc code trên nhánh `main` bằng `git -C ~/coding/VinaLawRAG/VinaLawRAG show main:<path>`. (Hạn chế phụ thuộc quá nhiều vào nguồn VinaLawRAG, vì nó là death project rồi. Hãy brainstorm để tìm cách giải quyết và đề xuất tối ưu mới !)

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Five canonical triage roles, label strings kept as-is (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), plus `done` for completed work. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: root `CONTEXT.md` + `docs/adr/`. See `docs/agents/domain.md`.

### TypeSafe / Jev

Skill `.agents/skills/typesafe-ai` (cài bằng `npx skills add typesafe-ai/skills --skill typesafe-ai --copy -a pi`, chỉ phạm vi
project, lock `skills-lock.json`). Dùng khi làm việc với Jev/TypeSafe (`src/traffic_law_chatbot/answer/jev.py`, ticket 14/15):
**đọc docs sống** `https://docs.typesafe.ai/llms.txt` (schema, primitives) **và**
`https://openrouter.ai/docs/guides/community/typesafe-sdk` (đường gọi) trước khi viết/sửa integration, không viết theo trí nhớ.
Jev đi qua OpenRouter System One API (`https://openrouter.ai/api/v1/systemone`, khoá `OPENROUTER_API_KEY` — ADR-0024 addendum
01/11/2026), không gọi thẳng TypeSafe. `jev-latest` là alias trượt phiên bản ⇒ ghim `JEV_MODEL` khi đã chốt ngưỡng, và ghi
`model` response vào trace.
